"""Victory / Defeat banners (0xB388F4 勝利, 0xB0DFEC 敗北; 240x160 8bpp tilemapped) in a rounded bold
face like the original maru-gothic kanji: drawn at 8x (tools/gfx/smooth.py), bilinear downscale,
quantized to the banner's palette. Index choice keeps the original's per-row indices (the palettes
hold many duplicate colours, one set per row band), so any palette effect behaves as in Japanese.
- VICTORY: white -> pink fill, salmon ring, thin pink rim, on the rebuilt pink oval.
- DEFEAT: white -> grey fill, dark grey ring, deep grey extrusion down-right, letters staggered.
usage: banners2.py [--sheet OUT.png]  -> gfx/en/mbm/<name>.png (run tilebudget.py after)"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smooth as sm

S = 8
VIC, DEF = '0b388f4_240x160', '0b0dfec_240x160'


def row_index_map(idx, pal):
    """colour -> {row: index} as the original used it, for index choice by row."""
    m = {}
    for y in range(idx.shape[0]):
        for i in set(idx[y].tolist()) - {0}:
            m.setdefault(tuple(pal[i]), {}).setdefault(y, i)
    return m


def pick(rgb, y, pal, cmap, allow):
    """nearest colour, then the index the original used for it nearest this row."""
    P = pal[allow]
    c = tuple(pal[allow[int(((P - rgb) ** 2).sum(-1).argmin())]])
    rows = cmap.get(c)
    if not rows:
        return allow[int(((P - rgb) ** 2).sum(-1).argmin())]
    ry = min(rows, key=lambda r: abs(r - y))
    return rows[ry]


def word(text, W, H, x0, x1, base, layers_at, size_max=60, sx=0.92, stagger=None, track=0.0):
    f = None
    size = size_max
    while True:
        f = sm.font('Fredoka-Bold.woff', size * S)
        w = sum(f.getlength(c) for c in text) * sx / S + track * (len(text) - 1)
        if w <= x1 - x0 or size < 10:
            break
        size -= 0.5
    canvas = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    x = x0 + ((x1 - x0) - w) / 2
    glyphs = []
    for i, ch in enumerate(text):
        img, ox, oy = sm.glyph(ch, f, layers_at, S, 0.0, sx)
        dy = stagger[i] if stagger else 0
        glyphs.append((img, int(x * S - ox), int((base + dy) * S - oy)))
        x += f.getlength(ch) * sx / S + track
    for img, px, py in glyphs:
        canvas.alpha_composite(img, (max(px, 0), max(py, 0)))
    return canvas, size


def grad(top, bot, k=1.0):
    def g(u):
        u = min(max(u, 0), 1) ** k
        return tuple(int(top[j] + (bot[j] - top[j]) * u) for j in range(3))
    return g


def render(name, bg_idx, layers, text, box, base, stagger=None, track=0.0, sx=0.92, size_max=60):
    ja, pal = sm.load(name)
    H, W = ja.shape
    cmap = row_index_map(ja, pal)
    allow = sorted(set(ja.ravel().tolist()) - {0})
    canvas, size = word(text, W, H, box[0], box[1], base, layers, size_max, sx, stagger, track)
    lr, la = sm.downscale(canvas, W, H)
    out = bg_idx.copy()
    bgrgb = pal[out]
    for y in range(H):
        for x in range(W):
            a = la[y, x]
            if a < 0.08:
                continue
            if out[y, x] == 0:
                if a < 0.5:
                    continue
                rgb = lr[y, x]
            else:
                rgb = bgrgb[y, x] * (1 - a) + lr[y, x] * a
            out[y, x] = pick(rgb, y, pal, cmap, allow)
    sm.save(name, out, pal)
    return size


def victory():
    ja, pal = sm.load(VIC)
    H, W = ja.shape
    # the pink oval behind the kanji (index 9), rebuilt clean
    bg = np.zeros_like(ja)
    m = Image.new('L', (W * S, H * S), 0)
    ImageDraw.Draw(m).ellipse([(7.5) * S, 71 * S, 231.5 * S, 135 * S], fill=255)
    m = np.array(m.resize((W, H), Image.BILINEAR)) >= 128
    bg[m] = 9
    layers = [(int(3.6 * S), (255, 115, 115), (0, 0)),
              (int(2.6 * S), (255, 213, 172), (0, 0)),
              (0, grad((255, 255, 255), (255, 189, 189), 1.4), (0, 0))]
    return render(VIC, bg, layers, 'VICTORY', (10, 230), 128, track=1.0, sx=0.48, size_max=120)


def defeat():
    ja, pal = sm.load(DEF)
    bg = np.zeros_like(ja)
    ex = int(6.5 * S)
    layers = [(int(2.4 * S), (156, 156, 156), (ex, ex))] + \
             [(int(2.4 * S), (156, 156, 156), (int(ex * k / 6), int(ex * k / 6))) for k in range(1, 6)] + \
             [(int(2.4 * S), (90, 90, 90), (0, 0)),
              (0, grad((238, 238, 238), (172, 172, 172), 1.2), (0, 0))]
    stagger = [-4, 2, -3, 3, -2, 4]
    return render(DEF, bg, layers, 'DEFEAT', (14, 222), 126, stagger=stagger, track=1.5, sx=0.5, size_max=120)


def sheet(path):
    rows = []
    for n in (VIC, DEF):
        a = Image.open(os.path.join(sm.JA, n + '.png')).convert('RGB')
        b = Image.open(os.path.join(sm.EN, n + '.png')).convert('RGB')
        o = Image.new('RGB', (484, 160), (255, 0, 255))
        o.paste(a, (0, 0)); o.paste(b, (244, 0)); rows.append(o)
    s = Image.new('RGB', (484, 324), (255, 0, 255))
    s.paste(rows[0], (0, 0)); s.paste(rows[1], (0, 164))
    s.resize((484 * 2, 324 * 2), Image.NEAREST).save(path)


if __name__ == '__main__':
    print('victory size', victory())
    print('defeat size', defeat())
    if '--sheet' in sys.argv:
        sheet(sys.argv[sys.argv.index('--sheet') + 1])
