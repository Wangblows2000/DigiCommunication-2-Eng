"""あなたとの勝敗 label strips (friend profile cards): 12 colour variants, each a 64x32 + 32x32 8bpp
linear MBM pair at 0xAE9BE4..0xAEF480. Side by side (96x32) they are exactly the name card's
region x 16..111, y 120..151 (same pixels outside the lettering, same palette): a sixth label row
under "Total W/L" for a friend's card. So the background comes straight from the Japanese name
card (no lettering there), and the label is drawn like the other card labels (specs/namecards.json:
k12 bold, fill 63, the card's outline index, left-aligned at card x 16): "W/L vs. You".
usage: anata.py [--sheet OUT.png]  -> gfx/en/mbm/<pair>.png"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

ROOT = redraw.ROOT
PAIRS = [('0ae9be4_64x32', '0aea088_32x32'), ('0aea350_64x32', '0aea81c_32x32'),
         ('0aeaae4_64x32', '0aeaf8c_32x32'), ('0aeb25c_64x32', '0aeb6dc_32x32'),
         ('0aeb9bc_64x32', '0aebea0_32x32'), ('0aec188_64x32', '0aec67c_32x32'),
         ('0aec95c_64x32', '0aece1c_32x32'), ('0aed100_64x32', '0aed57c_32x32'),
         ('0aed7e8_64x32', '0aedd28_32x32'), ('0aee044_64x32', '0aee540_32x32'),
         ('0aee844_64x32', '0aeecd0_32x32'), ('0aeef78_64x32', '0aef480_32x32')]
TEXT = 'W/L vs. You'
X, Y = 16, 120  # strip origin on the card


def main():
    cards = json.load(open(os.path.join(ROOT, 'gfx', 'specs', 'namecards.json'), encoding='utf-8'))
    done = []
    for (a, b), card in zip(PAIRS, cards):
        pa, pal = redraw.load(a)
        pb, _ = redraw.load(b)
        strip = [ra + rb for ra, rb in zip(pa, pb)]
        cj, _ = redraw.load(card['name'])
        same = sum(1 for y in list(range(0, 6)) + list(range(28, 32)) for x in range(96)
                   if strip[y][x] == cj[Y + y][X + x])
        cp, _ = redraw.load(card['name'], redraw.EN)  # top rows hold the EN "Total W/L" bottom
        px = [cp[Y + y][X:X + 96] for y in range(32)]
        assert same >= 880, (a, card['name'], same)
        fill, out = card['_colors']
        o = {'text': TEXT, 'font': 'k12', 'bold': 1, 'sp': 1, 'rect': [0, 11, 95, 25], 'align': 'l',
             'i': fill, 'o': out, 'o8': True}
        redraw.op_text(px, o)
        redraw.save(a, [r[:64] for r in px], pal)
        redraw.save(b, [r[64:] for r in px], pal)
        done += [a, b]
        print(a, b, card['name'], 'fill %d out %d' % (fill, out), o['_bbox'])
    if '--sheet' in sys.argv:
        redraw.compare(done, sys.argv[sys.argv.index('--sheet') + 1], 3)


if __name__ == '__main__':
    main()
