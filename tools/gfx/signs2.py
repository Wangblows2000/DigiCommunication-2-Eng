"""Smooth sign / lettering redraws for large scenery and CG art (240x160 8bpp linear, no tile budget):
erase the Japanese ink (colour predicate inside a rect, grown by 1 px), rebuild the background
(harmonic or row inpaint), then draw English at 8x and scale down bilinearly (tools/gfx/smooth.py).
Jobs build on top of the redraw.py spec of the same picture when one exists (gfx/specs/*.json),
so run this after redraw.py on those specs. usage: signs2.py [NAME_SUBSTR] [--sheet OUT.png]"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw
import smooth as sm

S = 8


def spec_for(name):
    for f in sorted(glob.glob(os.path.join(sm.ROOT, 'gfx', 'specs', '*.json'))):
        for sp in json.load(open(f, encoding='utf-8')):
            if sp['name'] == name and sp.get('dir') is None:
                return sp
    return None


def base(name):
    sp = spec_for(name)
    if sp:
        px, pal = redraw.apply(sp)
        return np.array(px, dtype=np.int32), np.array(pal[:768], dtype=np.float64).reshape(-1, 3)
    return sm.load(name)


# ink predicates on rgb (HxWx3 float)
def red(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return (r > 120) & (r - g > 70) & (r - b > 60)


def grey(lo=90, sat=34):
    def f(c):
        return (c.max(-1) - c.min(-1) < sat) & (c.mean(-1) > lo)
    return f


def dark(th=90):
    def f(c):
        return c.max(-1) < th
    return f


def yellowink(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return (r > 180) & (g > 170) & (b < 110)


def erase(idx, pal, rgb, rect, pred, grow=1, mode='harm', keep=None, grow_pred=None):
    x0, y0, x1, y1 = rect
    reg = np.zeros(idx.shape, bool)
    reg[y0:y1 + 1, x0:x1 + 1] = True
    ink = pred(rgb) & reg
    if grow:
        g = sm.dilate(ink, grow) & reg
        if grow_pred is not None:
            g &= grow_pred(rgb) | ink
        ink = g
    if keep is not None:
        ink &= ~keep(rgb)
    known = reg & ~ink & (idx != 0)
    if mode == 'rows':
        rgb = sm.inpaint_rows(rgb, known, ink)
    else:
        # harmonic fill needs a known border: widen the region by 2 px
        reg2 = sm.dilate(reg, 2)
        known = reg2 & ~ink & (idx != 0)
        rgb = sm.inpaint(rgb, known, ink, 500)
    return rgb, ink


def fit_layer(W, H, text, fnt, rect, layers, align='c', valign='c', angle=0.0, sx=1.0, size=None,
              vertical=False, lh=1.0):
    """Text (one line, or one char per line when vertical) fitted into rect (1x), drawn at S x.
    layers: [(stroke_1x, rgb|None|fn, (dx_1x, dy_1x))] back to front. Returns RGBA hi-res canvas."""
    x0, y0, x1, y1 = rect
    rw, rh = (x1 - x0 + 1) * S, (y1 - y0 + 1) * S
    pad = max(l[0] for l in layers) * S * 2
    lines = list(text) if vertical else [text]

    def run(em):
        f = sm.font(fnt, em)
        ims = []
        for t in lines:
            L = [(int(sw * S * em / (size * S) if size else sw * S), col, (int(dx * S), int(dy * S)))
                 for sw, col, (dx, dy) in layers]
            img, ox, oy = sm.glyph(t, f, L, S, 0.0, sx)
            bb = img.getbbox() or (0, 0, 1, 1)
            ims.append(img.crop(bb))
        gap = int(em * 0.08 * lh) if vertical else 0
        Wt = max(i.width for i in ims)
        Ht = sum(i.height for i in ims) + gap * (len(ims) - 1)
        out = Image.new('RGBA', (Wt, Ht), (0, 0, 0, 0))
        y = 0
        for i in ims:
            out.alpha_composite(i, ((Wt - i.width) // 2, y))
            y += i.height + gap
        if angle:
            out = out.rotate(angle, Image.BICUBIC, expand=True)
            out = out.crop(out.getbbox())
        return out

    if size:
        img = run(size * S)
    else:
        em = 40 * S
        for _ in range(3):
            img = run(em)
            em = em * min(rw / img.width, rh / img.height)
        img = run(em)
    canvas = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    px = x0 * S + {'l': 0, 'c': (rw - img.width) // 2, 'r': rw - img.width}[align]
    py = y0 * S + {'t': 0, 'c': (rh - img.height) // 2, 'b': rh - img.height}[valign]
    canvas.alpha_composite(img, (int(px), int(py)))
    return canvas


def draw(idx, pal, canvas, allow=None, clip=None):
    H, W = idx.shape
    lr, la = sm.downscale(canvas, W, H)
    allow = allow or set(range(1, len(pal)))
    region = None
    if clip:
        region = np.zeros(idx.shape, bool)
        x0, y0, x1, y1 = clip
        region[y0:y1 + 1, x0:x1 + 1] = True
    return sm.compose(idx, pal, pal[idx], lr, la, allow, region)


def commit(idx, pal, rgb, mask, allow=None):
    allow = allow or set(range(1, len(pal)))
    q = sm.quantize(rgb, pal, allow)
    out = idx.copy()
    out[mask] = q[mask]
    return out


# ---- jobs ----
RED = [(1.0, (164, 41, 41), (0.6, 0.6)), (0, (240, 0, 0), (0, 0))]
WHITE_GREY = [(1.0, (139, 131, 123), (0.4, 0.4)), (0, (246, 246, 246), (0, 0))]


def panes(name, pred, style, grow_pred=None):
    idx, pal = base(name)
    H, W = idx.shape
    rgb = pal[idx]
    rgb, m1 = erase(idx, pal, rgb, (90, 25, 153, 47), pred, grow=2, grow_pred=grow_pred)
    rgb, m2 = erase(idx, pal, rgb, (167, 33, 195, 53), pred, grow=2, grow_pred=grow_pred)
    idx = commit(idx, pal, rgb, m1 | m2)
    idx = draw(idx, pal, fit_layer(W, H, 'VIDEO', 'Fredoka-Bold.woff', (95, 26, 148, 45), style, angle=-2, sx=0.9))
    idx = draw(idx, pal, fit_layer(W, H, 'GAMES', 'Fredoka-Bold.woff', (168, 35, 195, 52), style, angle=-4, sx=0.6))
    return idx, pal


def job_cd5488():
    name = '0cd5488_240x160'
    def paneblue(c):
        return ~(((c[..., 2] > 215) & (c[..., 1] > 215)) | (c.min(-1) > 236))
    idx, pal = panes(name, red, RED, grow_pred=paneblue)
    H, W = idx.shape
    rgb = pal[idx]
    # right-edge vertical sign ..ーマーズ (yellow, cut by the screen edge) -> stacked GAMERS
    rgb, m = erase(idx, pal, rgb, (223, 36, 239, 95), yellowink, grow=1, grow_pred=lambda c: sat(c) > 40)
    # bottom-left wrapped strip (image rows 0..23): 大バー.. (big bargain) -> BIG / SALE
    rgb, m2 = erase(idx, pal, rgb, (29, 0, 43, 23), lambda c: red(c) | (c.max(-1) < 120), grow=1,
                    grow_pred=lambda c: c.min(-1) < 225)
    idx = commit(idx, pal, rgb, m | m2)
    idx = draw(idx, pal, fit_layer(W, H, 'GAMERS', 'Fredoka-Bold.woff', (230, 38, 239, 93),
                                   [(0.6, (139, 131, 0), (0, 0)), (0, (255, 238, 0), (0, 0))], vertical=True))
    idx = draw(idx, pal, fit_layer(W, H, 'BIG', 'Fredoka-Bold.woff', (30, 1, 42, 9), [(0, (230, 0, 0), (0, 0))]))
    idx = draw(idx, pal, fit_layer(W, H, 'SALE', 'Fredoka-Bold.woff', (30, 12, 42, 21), [(0, (16, 16, 16), (0, 0))], sx=0.8))
    return name, idx, pal


def sat(c):
    return c.max(-1) - c.min(-1)


def job_cda5b4():
    name = '0cda5b4_240x160'
    idx, pal = panes(name, lambda c: (sat(c) < 40) & (c.mean(-1) > 60), WHITE_GREY,
                     grow_pred=lambda c: sat(c) < 150)
    H, W = idx.shape
    rgb = pal[idx]
    # big brush sign ブラックゲーマーズ -> BLACK GAMERS in black marker, like the original brush
    rgb, m = erase(idx, pal, rgb, (42, 62, 208, 106), dark(110), grow=1, grow_pred=lambda c: sat(c) < 150)
    rgb, m2 = erase(idx, pal, rgb, (223, 36, 239, 95), dark(110), grow=1, grow_pred=lambda c: sat(c) < 150)
    idx = commit(idx, pal, rgb, m | m2)
    idx = draw(idx, pal, fit_layer(W, H, 'GAMERS', 'Fredoka-Bold.woff', (230, 38, 239, 93),
                                   [(0, (16, 16, 16), (0, 0))], vertical=True))
    idx = draw(idx, pal, fit_layer(W, H, 'BLACK GAMERS', 'PermanentMarker.woff', (50, 68, 196, 102),
                                   [(0.55, (8, 8, 8), (0, 0)), (0, (8, 8, 8), (0, 0))], angle=-3, sx=0.92))
    return name, idx, pal


def bright_lowsat(c):
    return (sat(c) < 50) & (c.min(-1) > 200)


def job_ca7490():
    """Shopping street with the townspeople in front (same shops as 0xCE9FE8, closer view):
    ずるり / らーめん orange sign, ズルズレ red sign, 福 on the red cat sign."""
    name = '0ca7490_240x160'
    idx, pal = base(name)
    H, W = idx.shape
    rgb = pal[idx]
    orange = lambda c: (c[..., 0] > 200) & (c[..., 2] < 150) & (sat(c) > 60)
    rgb, m1 = erase(idx, pal, rgb, (213, 20, 239, 35), bright_lowsat, grow=1, grow_pred=lambda c: ~orange(c))
    rgb, m2 = erase(idx, pal, rgb, (206, 30, 239, 52), lambda c: (sat(c) < 60) & (c.max(-1) < 170), grow=1,
                    grow_pred=lambda c: ~orange(c))
    rgb, m3 = erase(idx, pal, rgb, (204, 62, 239, 90), bright_lowsat, grow=1, grow_pred=lambda c: ~red(c))
    rgb, m4 = erase(idx, pal, rgb, (9, 58, 25, 72), yellowink, grow=1, grow_pred=lambda c: ~red(c))
    idx = commit(idx, pal, rgb, m1 | m2 | m3 | m4)
    idx = draw(idx, pal, fit_layer(W, H, 'SLURP', 'Fredoka-Bold.woff', (216, 22, 243, 34),
                                   [(0, (255, 255, 255), (0, 0))], angle=8))
    idx = draw(idx, pal, fit_layer(W, H, 'RAMEN', 'Kalam-Bold.woff', (208, 37, 246, 50),
                                   [(0, (41, 41, 41), (0, 0))], angle=8))
    idx = draw(idx, pal, fit_layer(W, H, 'SLURP!', 'Bangers.woff', (206, 64, 238, 88),
                                   [(0, (255, 255, 255), (0, 0))], angle=6))
    idx = pixtext(idx, pal, 'LUCK', (8, 62, 26, 68), (255, 230, 0), (140, 20, 20))
    return name, idx, pal


def nearest(pal, c):
    return int(((pal[1:] - np.array(c)) ** 2).sum(-1).argmin()) + 1


def pixtext(idx, pal, text, rect, color, shadow=None, font='tiny'):
    """Small crisp label with redraw.py's pixel fonts (smooth text is illegible below ~7 px)."""
    px = idx.tolist()
    o = {'text': text, 'font': font, 'rect': list(rect), 'i': nearest(pal, color)}
    if shadow:
        o.update({'s': nearest(pal, shadow), 'sdx': 0, 'sdy': 1})
    redraw.op_text(px, o)
    return np.array(px, dtype=np.int32)


def job_c16058():
    """CG: two tilted blue letter tiles of a shop sign behind the boys, white katakana cut by the
    picture top and the heads -> white "G" / "A" (sign letters, same cut)."""
    name = '0c16058_240x160'
    idx, pal = base(name)
    H, W = idx.shape
    rgb = pal[idx]
    blue = lambda c: (c[..., 2] > c[..., 0] + 60) & (c[..., 2] < 200)
    reg = np.zeros(idx.shape, bool)
    reg[24:73, 60:171] = True
    m = sm.dilate((rgb.min(-1) > 250) & reg, 5) & reg & ((rgb[..., 2] > rgb[..., 0] + 12) | (rgb.min(-1) > 140))
    known = sm.dilate(reg, 2) & (rgb[..., 2] > 190) & (rgb[..., 0] < 40) & ~m
    rgb = sm.inpaint(rgb, known, m, 500)
    idx = commit(idx, pal, rgb, m)
    tile = lambda c: (c[..., 2] > 150) & (c[..., 0] < 40)  # draw only on the blue tiles
    keep = tile(pal[idx])
    for ch, rect in (('G', (84, 22, 112, 48)), ('A', (128, 34, 156, 60))):
        cv = fit_layer(W, H, ch, 'Fredoka-Bold.woff', rect,
                       [(0, (0, 0, 106), (1.2, 1.2)), (0, (255, 255, 255), (0, 0))], angle=-28)
        lr, la = sm.downscale(cv, W, H)
        la[~keep] = 0
        idx = sm.compose(idx, pal, pal[idx], lr, la, set(range(1, 256)))
    return name, idx, pal


JOBS = [job_cd5488, job_cda5b4, job_ca7490, job_c16058]


def main():
    a = sys.argv[1:]
    sheet = None
    if '--sheet' in a:
        i = a.index('--sheet'); sheet = a[i + 1]; del a[i:i + 2]
    names = []
    for j in JOBS:
        if a and a[0] not in j.__name__:
            continue
        name, idx, pal = j()
        sm.save(name, idx, pal)
        names.append(name)
    print('drew', names)
    if sheet:
        redraw.compare(names, sheet, 2)


if __name__ == '__main__':
    main()
