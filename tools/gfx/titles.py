"""Manager rank titles list MBM 0xB452A4 (96x320, 8bpp, tilemapped, 476 tile slots, all used):
13 bands (神様店長 .. ビンボー神店長) of light text, mid-tone outline and a soft drop shadow on a
dithered vertical gradient. Background: tile column 0 (x 0..7, plain) copied across every column
(whole 8x8 cells, so plain tiles dedupe). Per band: fill = commonest light index of the original
lettering, outline = commonest index touching it, shadow = commonest of the rest.
usage: titles.py [--sheet OUT.png]  -> gfx/en/mbm/0b452a4_96x320.png (run tilebudget.py after)"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

NAME = '0b452a4_96x320'
# script strings ui:0xaaff00.. (work/tl/out); イケてる店長 has no script string
TITLES = ['God Manager', 'Miracle Manager', 'Perfect Manager', 'Hyper Manager', 'Gorgeous Manager',
          'Charisma Manager', 'Ace Manager', 'Great Manager', 'Cool Manager', 'Plain Manager',
          'So-So Manager', 'Useless Manager', 'Poverty God Manager']
FONT = {'Poverty God Manager': 'h5x10'}


SMOOTH = True  # rounded bold face drawn at 8x and scaled down (like the kana); False = pixel font


def smooth_title(px, pal, text, cy, light, out, sh, bg):
    """Fredoka Bold, outline + soft drop shadow at 8x, bilinear downscale, quantized to the band's
    own ink colours (fill / outline / shadow) over the background indices of its rows."""
    import numpy as np
    from PIL import Image
    import smooth as sm
    S = 8
    P = np.array(pal[:768], dtype=np.float64).reshape(-1, 3)
    col = lambda i: tuple(int(v) for v in P[i])
    layers = [(int(1.5 * S), col(sh), (int(1.0 * S), int(1.0 * S))),
              (int(1.5 * S), col(out), (0, 0)),
              (0, col(light), (0, 0))]
    size, sx = 15.0, 1.0
    while True:  # fit 90 px: condense first (down to 0.78), then shrink
        f = sm.font('Fredoka-Bold.woff', size * S)
        w = f.getlength(text) * sx / S + 3
        if w <= 90:
            break
        if sx > 0.78:
            sx -= 0.02
        else:
            size -= 0.25
    H, W = len(px), len(px[0])
    canvas = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    img, ox, oy = sm.glyph(text, f, layers, S, 0.0, sx)
    l, t, r, b = f.getbbox('M', anchor='ls')
    base = cy + (b - t) / S / 2 - 0.5  # cap height centred on the band
    x = (W - (f.getlength(text) * sx / S)) / 2
    canvas.alpha_composite(img, (int(x * S - ox), int(base * S - oy)))
    lr, la = sm.downscale(canvas, W, H)
    idx = np.array(px, dtype=np.int32)
    allow = set(bg) | {light, out, sh}
    new = sm.compose(idx, P, P[idx], lr, la, allow, thr=0.15)
    for y in range(H):
        px[y] = [int(v) for v in new[y]]


def lum(pal, i):
    return pal[3 * i] * 3 + pal[3 * i + 1] * 6 + pal[3 * i + 2]


def main():
    orig, pal = redraw.load(NAME)
    H, W = len(orig), len(orig[0])
    bgset = [set(orig[y][0:8]) for y in range(H)]
    ink = [[orig[y][x] not in bgset[y] for x in range(W)] for y in range(H)]
    bands, cur = [], None
    for y in range(H):
        if any(ink[y][8:88]):
            cur = [y, y] if cur is None else [cur[0], y]
        elif cur:
            if cur[1] - cur[0] > 4:
                bands.append(cur)
            cur = None
    if cur:
        bands.append(cur)
    assert len(bands) == len(TITLES), bands
    px = [r[:] for r in orig]
    for y in range(H):  # every 8x8 cell = the plain column-0 cell of its row (no stray dither dots)
        for x in range(8, W):
            px[y][x] = orig[y][x % 8]
    for (y0, y1), t in zip(bands, TITLES):
        c = collections.Counter(orig[y][x] for y in range(y0, y1 + 1) for x in range(W) if ink[y][x])
        light = c.most_common(1)[0][0]
        L = lum(pal, light)
        top = [i for i, _ in c.most_common(10) if i != light and lum(pal, i) < L]
        top.sort(key=lambda i: -c[i] * (L - lum(pal, i)))
        out, sh = top[0], top[1]
        cy = (y0 + y1) // 2
        if SMOOTH:
            smooth_title(px, pal, t, cy, light, out, sh, {v for y in range(y0 - 3, y1 + 4) for v in bgset[y]})
            print('%-20s rows %3d-%3d smooth' % (t, y0, y1))
            continue
        # bold like the original; tighter spacing before a smaller font
        for font, bold, sp in (('h6x12', True, 1), ('h6x12', True, 0), ('h5x10', True, 1),
                               ('h5x10', True, 0), ('h5x10', False, 1)):
            o = {'text': t, 'font': font, 'bold': bold, 'sp': sp, 'rect': [1, cy - 9, 94, cy + 9],
                 'i': light, 'o': out, 'o8': True, 's': sh, 'sdx': 1, 'sdy': 1}
            trial = [r[:] for r in px]
            redraw.op_text(trial, o)
            if o['_bbox'][0] < 1 or o['_bbox'][2] > 94:
                continue
            px[:] = trial
            break
        else:
            raise SystemExit('no fit: ' + t)
        print('%-20s rows %3d-%3d fill %02x outline %02x shadow %02x ink %s' % (t, y0, y1, light, out, sh, o['_bbox']))
    redraw.save(NAME, px, pal)
    if '--sheet' in sys.argv:
        redraw.compare([NAME], sys.argv[sys.argv.index('--sheet') + 1], 3)


if __name__ == '__main__':
    main()
