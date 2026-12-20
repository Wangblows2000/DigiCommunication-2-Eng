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


GAMES_RECT, GAMES_ANGLE = (165, 27, 199, 45), -10


def panes(name, pred, style, grow_pred=None):
    idx, pal = base(name)
    H, W = idx.shape
    rgb = pal[idx]
    rgb, m1 = erase(idx, pal, rgb, (90, 25, 153, 47), pred, grow=2, grow_pred=grow_pred)
    rgb, m2 = erase(idx, pal, rgb, (167, 33, 195, 53), pred, grow=2, grow_pred=grow_pred)
    idx = commit(idx, pal, rgb, m1 | m2)
    idx = draw(idx, pal, fit_layer(W, H, 'VIDEO', 'Fredoka-Bold.woff', (95, 26, 148, 45), style, angle=-2, sx=0.9))
    # GAMES as tall as VIDEO: tilted up so its right end clears the head in the pane's lower right
    idx = draw(idx, pal, fit_layer(W, H, 'GAMES', 'Fredoka-Bold.woff', GAMES_RECT, style,
                                   angle=GAMES_ANGLE, sx=0.8))
    return idx, pal


def job_cd5488():
    name = '0cd5488_240x160'
    def paneblue(c):
        return ~(((c[..., 2] > 215) & (c[..., 1] > 215)) | (c.min(-1) > 236))
    idx, pal = panes(name, red, RED, grow_pred=paneblue)
    H, W = idx.shape
    rgb = pal[idx]
    # right-edge vertical sign ..ーマーズ (yellow, cut by the screen edge) -> stacked GAMERS
    # grow over the ink's brown outline (a48b83, b49c83) and dark edge (6a6a73), not the grey grout
    rgb, m = erase(idx, pal, rgb, (219, 36, 239, 95), yellowink, grow=2,
                   grow_pred=lambda c: (sat(c) > 25) | (c.max(-1) < 130))
    # bottom-left wrapped strip (image rows 0..23): 大バー.. (big bargain) -> BIG / SALE
    rgb, m2 = erase(idx, pal, rgb, (29, 0, 43, 23), lambda c: red(c) | (c.max(-1) < 120), grow=1,
                    grow_pred=lambda c: c.min(-1) < 225)
    idx = commit(idx, pal, rgb, m | m2)
    # the ズ's left leg crossed the wall's grout: the harmonic fill left a grey blob there, so
    # repaint it white tile and continue the grout lines (measured on the JA picture)
    blob = m.copy()
    blob[:74] = False
    blob[96:] = False
    idx[blob] = nearest(pal, (246, 246, 246))
    gr = nearest(pal, (164, 164, 164))
    for (ax, ay), (bx, by) in (((227, 75), (226, 83)), ((224, 85), (219, 102)), ((214, 82), (226, 84))):
        n = max(abs(bx - ax), abs(by - ay))
        for t in range(n + 1):
            x, y = round(ax + (bx - ax) * t / n), round(ay + (by - ay) * t / n)
            if blob[y, x] or pal[idx[y, x]].mean() > 225:
                idx[y, x] = gr
    wt = nearest(pal, (246, 246, 246))
    for y in range(74, 97):  # stray grey specks left between the strokes
        for x in range(219, 232):
            nb = idx[y - 1:y + 2, x - 1:x + 2]
            if pal[idx[y, x]].mean() < 225 and (pal[nb].mean(-1) > 225).sum() >= 7:
                idx[y, x] = wt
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
    rgb, m1 = erase(idx, pal, rgb, (213, 20, 239, 39), bright_lowsat, grow=1, grow_pred=lambda c: ~orange(c))
    rgb, m2 = erase(idx, pal, rgb, (206, 30, 239, 55), lambda c: (sat(c) < 60) & (c.max(-1) < 170), grow=1,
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
    idx0 = idx.copy()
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
    for ch, rect in (('G', (84, 22, 112, 48)), ('A', (122, 32, 150, 58))):
        cv = fit_layer(W, H, ch, 'Fredoka-Bold.woff', rect,
                       [(0, (0, 0, 106), (1.2, 1.2)), (0, (255, 255, 255), (0, 0))], angle=-28)
        lr, la = sm.downscale(cv, W, H)
        la[~keep] = 0
        idx = sm.compose(idx, pal, pal[idx], lr, la, set(range(1, 256)))
    # right tile's edge runs (167,25) -> (156,45): the white gap past it is background, not kana
    # (the inpaint turned it blue); restore it and redraw the navy edge line on the tile side
    navy = int(idx0[30, 164])
    for y in range(24, 73):
        e = 167 - 0.55 * (y - 25)
        for x in range(int(e) + 1, 171):
            idx[y, x] = idx0[y, x]
        if tile(pal[idx[y, int(e) - 1:int(e)]]).any():
            idx[y, int(e)] = navy
    return name, idx, pal


TOP = 24  # 240x160 scenery/CG pictures wrap: picture row 0 = image row 24


def unwrap(idx):
    return np.roll(idx, -TOP, axis=0)


def rewrap(idx):
    return np.roll(idx, TOP, axis=0)


def grown(reg, r):
    """sm.dilate without wrapping round the picture edges (np.roll would pull the bottom rows'
    colours into a fill at the top)."""
    d = sm.dilate(reg, r)
    ys, xs = np.nonzero(reg)
    d[:max(0, ys.min() - r)] = False
    d[ys.max() + r + 1:] = False
    d[:, :max(0, xs.min() - r)] = False
    d[:, xs.max() + r + 1:] = False
    return d


def despeckle(idx, pal, m, d=40, passes=2):
    """Inside the rebuilt area m: a pixel much darker than its 8 neighbours' median (a quantize
    speck from the inpaint) takes the commonest neighbour index."""
    idx = idx.copy()
    H, W = idx.shape
    for _ in range(passes):
        lum = pal[idx].mean(-1)
        for y, x in np.argwhere(m):
            if y in (0, H - 1) or x in (0, W - 1):
                continue
            nb = idx[y - 1:y + 2, x - 1:x + 2].ravel()
            nb = np.delete(nb, 4)
            nl = pal[nb].mean(-1)
            grey = (pal[nb].max(-1) - pal[nb].min(-1) < 24).sum() >= 6
            if grey and lum[y, x] < np.median(nl) - d and (nl < lum[y, x] + 20).sum() <= 2:
                v, c = np.unique(nb, return_counts=True)
                idx[y, x] = v[c.argmax()]
    return idx


def sfx(idx, pal, regions, ink, bgp, texts, keep=()):
    """Comic sound effect in a CG (picture space): erase ink (pred) inside regions plus the black
    drop shadow next to it, rebuild the backdrop (harmonic), then draw each (text, font, rect,
    angle, sx, layers) only over backdrop pixels, so the characters stay in front."""
    H, W = idx.shape
    rgb = pal[idx]
    reg = np.zeros(idx.shape, bool)
    m = np.zeros(idx.shape, bool)
    for x0, y0, x1, y1, *p in regions:  # optional 5th item: this region's own ink predicate
        r = np.zeros(idx.shape, bool)
        r[y0:y1 + 1, x0:x1 + 1] = True
        reg |= r
        m |= (p[0] if p else ink)(rgb) & r
    blue = rgb[..., 2] > rgb[..., 0] + 20
    # black drop shadow and the lettering's anti-aliased edges (browns, oranges) next to the ink
    m |= sm.dilate(m, 3) & reg & ((rgb.max(-1) < 90) | ((sat(rgb) > 30) & ~blue))
    m |= sm.dilate(m, 2) & reg & (rgb.max(-1) < 90)  # shadow pixels a little further out
    m |= sm.dilate(m, 1) & reg & (bgp(rgb) | ink(rgb) | (rgb.max(-1) < 90))
    for x0, y0, x1, y1 in keep:  # lettering that stays (e.g. a Latin emblem letter)
        m[y0:y1 + 1, x0:x1 + 1] = False
    known = grown(reg, 2) & ~m & bgp(rgb)
    rgb = sm.inpaint(rgb, known, m, 800)
    grey_ids = {i for i in range(1, len(pal)) if pal[i].max() - pal[i].min() < 16}
    idx = commit(idx, pal, rgb, m, grey_ids)  # backdrop is white/grey: no coloured speckles
    idx = despeckle(idx, pal, grown(reg, 2) & ~sm.dilate(ink(pal[idx]), 1))
    back = bgp(pal[idx]) | m
    for text, fnt, rect, angle, sx, layers, *clip in texts:
        cv = fit_layer(W, H, text, fnt, rect, layers, angle=angle, sx=sx)
        lr, la = sm.downscale(cv, W, H)
        la[~back] = 0
        for x0, y0, x1, y1 in clip:  # keep-out boxes (a character's hair that reads as backdrop)
            la[max(0, y0):y1 + 1, max(0, x0):x1 + 1] = 0
        # blend edges only into the grey ramp and the lettering's own hue (pinks would otherwise
        # quantize to stray browns/yellows)
        hue = {i for i in range(1, len(pal)) if ink(pal[i][None])[0]}
        idx = sm.compose(idx, pal, pal[idx], lr, la, grey_ids | hue, thr=0.2)
    return idx


SHADOW_RED = [(0, (16, 16, 16), (1.6, 1.6)), (0, (232, 0, 0), (0, 0))]


def job_c50100():
    """CG: the four Black Gema Gema Gang members leaning in. Red block katakana with black drop
    shadows arc around them: ズイッ (left, the lean-in) and ウィーン (top). The red "B" and the
    yellow "S" are Latin (gang emblem) and stay; the yellow dashes of the long vowel go with ウィーン.
    -> LOOM! / WHIRR (flag: work/gfx/flags.tsv)."""
    name = '0c50100_240x160'
    idx, pal = base(name)
    idx = unwrap(idx)
    whiteish = lambda c: (sat(c) < 40) & (c.mean(-1) > 120)
    ink = lambda c: red(c) | yellowink(c)
    # keep the B emblem (picture x 6..24, y 4..22) and the S (y >= 104)
    idx = sfx(idx, pal, [(0, 23, 38, 100), (14, 0, 30, 20, yellowink), (30, 0, 46, 6, yellowink),
                         (50, 0, 150, 34)], ink, whiteish,
              [('LOOM!', 'Bangers.woff', (0, 22, 36, 76), 70, 1.0, SHADOW_RED),
               ('WHIRRR', 'Bangers.woff', (60, -12, 140, 40), 18, 1.0, SHADOW_RED, (0, 0, 58, 44))],
              keep=[(0, 0, 20, 15), (28, 76, 40, 92)])  # 2nd: yellow hair clip, not SFX
    return name, rewrap(idx), pal


def job_cb141c():
    """CG: the Black Gema Gema boss in front of the Black Gamers store. The orange awning carries the
    black brush name ブラックゲーマーズ, cut by both picture edges and hidden behind her head ->
    BLACK GAMERS in the brush marker used for the same store's sign (0xCDA5B4)."""
    name = '0cb141c_240x160'
    idx, pal = base(name)
    idx = unwrap(idx)
    H, W = idx.shape
    rgb = pal[idx]
    # awning (246,197,131) vs her hair (246,230,156)
    orange = lambda c: (c[..., 0] > 200) & (c[..., 0] - c[..., 2] > 60) & (c[..., 1] < 215)
    reg = np.zeros(idx.shape, bool)
    reg[0:37, 0:73] = True
    reg[0:12, 73:88] = True
    reg[0:37, 186:240] = True
    reg[0:6, 176:186] = True
    m = (rgb.max(-1) < 150) & reg
    m |= sm.dilate(m, 2) & reg & ~orange(rgb) & (rgb.mean(-1) > 150)  # the brush's pale rim
    m |= sm.dilate(m, 1) & reg & ~orange(rgb)
    # the awning's own bottom outline and the dog ears are as dark as the brush: keep every
    # non-orange component that reaches below the awning (row >= 37)
    non = ~orange(rgb) & (rgb.max(-1) < 225) & (rgb[..., 0] - rgb[..., 2] < 40)
    non[:28] = False  # the brush strokes touch the hat outline higher up: erase those
    non[:33, :66] = False  # a stroke tail reaches the awning hem at x 17..22
    low = np.zeros(idx.shape, bool)
    low[37:] = non[37:]
    while True:
        g = sm.dilate(low, 1) & non
        if (g == low).all():
            break
        low = g
    m &= ~low
    # the awning is one flat orange (index 93 = 246,197,131 on ~90% of its pixels): a harmonic
    # inpaint quantized into mottled patches with box edges, so fill the flat colour
    allow = {i for i in range(1, len(pal)) if orange(pal[i][None])[0] and pal[i][1] > 150}
    flat = nearest(pal, (246, 197, 131))
    idx = idx.copy()
    idx[m] = flat
    # lone brush-AA leftovers (other oranges) surrounded by the flat colour
    for y, x in np.argwhere(reg & (idx != flat)):
        nb = idx[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
        if (nb == flat).sum() >= (6 if orange(pal[idx[y, x]][None])[0] else 7):
            idx[y, x] = flat
    back = orange(pal[idx]) & (np.arange(H)[:, None] < 38)  # awning only, behind her
    ink = {i for i in range(1, len(pal)) if pal[i].max() < 110 and sat(pal[i][None])[0] < 30}
    for text, rect in (('BLACK', (-44, 1, 68, 37)), ('GAMERS', (100, 1, 236, 37))):
        cv = fit_layer(W, H, text, 'PermanentMarker.woff', rect, [(0, (66, 66, 66), (0, 0))], sx=0.9)
        lr, la = sm.downscale(cv, W, H)
        la[~back] = 0
        idx = sm.compose(idx, pal, pal[idx], lr, la, allow | ink, thr=0.2)
    return name, rewrap(idx), pal


def job_cee5c4():
    """Scenery (hospital + panda): small wooden sign あきち (vacant lot) on the grass at the
    picture bottom (wraps: picture rows 131..150 = image rows 155..159 + 0..14) -> VACANT / LOT
    in the tiny caps font, ink colour of the brush kana. HOSPITAL comes from signs.json."""
    name = '0cee5c4_240x160'
    idx, pal = base(name)
    idx = unwrap(idx)
    x0, y0, x1, y1 = 39, 132, 61, 147
    box = idx[y0:y1 + 1, x0:x1 + 1]
    vals, cnt = np.unique(box, return_counts=True)
    board = int(vals[cnt.argmax()])
    dark = pal[box].mean(-1) < pal[board].mean() - 25  # brush ink and its AA
    ink = pal[box[dark]][pal[box[dark]].mean(-1).argmin()]
    box[dark] = board
    idx[y0:y1 + 1, x0:x1 + 1] = box
    idx = pixtext(idx, pal, 'VACANT', (38, 133, 62, 138), ink)
    idx = pixtext(idx, pal, 'LOT', (38, 140, 62, 145), ink)
    return name, rewrap(idx), pal


def job_ccc144():
    """CG: two students on Maneki Neko Street (blurred shop signs behind them; survey miss found by
    the 2026-12-20 zoomed re-check): red cat sign 福 -> LUCK (as on 0xCA7490), the cut らー.. on the
    orange sign -> "RA" (RAMEN, cut by the frame), kana fragment on the white panel and kanji on the
    red lantern (both half hidden by his head) erased."""
    name = '0ccc144_240x160'
    idx, pal = base(name)
    H, W = idx.shape
    rgb = pal[idx]
    orange = lambda c: (c[..., 0] > 200) & (c[..., 2] < 150) & (sat(c) > 60)
    paleyellow = lambda c: (c[..., 0] > 190) & (c[..., 1] > 180) & (c[..., 2] < 170) & (sat(c) > 40)
    rgb, m1 = erase(idx, pal, rgb, (5, 81, 19, 96), paleyellow, grow=2, grow_pred=lambda c: ~red(c))
    rgb, m2 = erase(idx, pal, rgb, (219, 44, 239, 70), lambda c: (sat(c) < 60) & (c.max(-1) < 170), grow=1,
                    grow_pred=lambda c: ~orange(c))
    # red panel: white kana strokes -> red; lantern: grey kanji strokes -> red
    rgb, m3 = erase(idx, pal, rgb, (208, 96, 224, 110), lambda c: (sat(c) < 50) & (c.min(-1) > 200), grow=1,
                    grow_pred=lambda c: ~red(c) & (c.min(-1) > 150))
    rgb, m4 = erase(idx, pal, rgb, (228, 92, 239, 126), lambda c: (sat(c) < 70) & (c.max(-1) < 180), grow=1,
                    grow_pred=lambda c: ~red(c))
    sign = idx[81:97, 5:20]
    flat = np.bincount(sign[red(pal[sign])]).argmax()  # the sign's flat red (inpaint left a blotch)
    idx = commit(idx, pal, rgb, m1 | m2 | m3 | m4)
    idx[m1] = flat
    px = idx.tolist()
    redraw.op_text(px, {'lines': ['LU', 'CK'], 'font': 'tiny', 'rect': [7, 82, 17, 95], 'lh': 6,
                        'i': nearest(pal, (255, 235, 60))})
    idx = np.array(px, dtype=np.int32)
    idx = draw(idx, pal, fit_layer(W, H, 'RA', 'Kalam-Bold.woff', (223, 48, 239, 64),
                                   [(0, (41, 41, 41), (0, 0))], angle=8, align='l'))
    return name, idx, pal


JOBS = [job_ccc144, job_cd5488, job_cda5b4, job_ca7490, job_c16058, job_c50100, job_cb141c, job_cee5c4]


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
