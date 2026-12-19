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
    for ty in range(H // 8):  # each 8x8 cell with lettering -> nearest lettering-free cell in its row
        free = [tx for tx in range(W // 8) if not any(ink[y][x] for y in range(ty * 8, ty * 8 + 8)
                                                       for x in range(tx * 8, tx * 8 + 8))]
        for tx in range(W // 8):
            if tx in free:
                continue
            src = min(free, key=lambda f: abs(f - tx))
            for y in range(ty * 8, ty * 8 + 8):
                for x in range(8):
                    px[y][tx * 8 + x] = orig[y][src * 8 + x]
    for (y0, y1), t in zip(bands, TITLES):
        c = collections.Counter(orig[y][x] for y in range(y0, y1 + 1) for x in range(W) if ink[y][x])
        light = c.most_common(1)[0][0]
        L = lum(pal, light)
        top = [i for i, _ in c.most_common(10) if i != light and lum(pal, i) < L]
        top.sort(key=lambda i: -c[i] * (L - lum(pal, i)))
        out, sh = top[0], top[1]
        cy = (y0 + y1) // 2
        o = {'text': t, 'font': FONT.get(t, 'h6x12'), 'rect': [1, cy - 9, 94, cy + 9], 'i': light,
             'o': out, 'o8': True, 's': sh, 'sdx': 1, 'sdy': 1}
        redraw.op_text(px, o)
        print('%-20s rows %3d-%3d fill %02x outline %02x shadow %02x ink %s' % (t, y0, y1, light, out, sh, o['_bbox']))
    redraw.save(NAME, px, pal)
    if '--sheet' in sys.argv:
        redraw.compare([NAME], sys.argv[sys.argv.index('--sheet') + 1], 3)


if __name__ == '__main__':
    main()
