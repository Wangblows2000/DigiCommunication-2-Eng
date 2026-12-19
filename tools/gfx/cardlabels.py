"""Shop-card (name card) screens: 12 x 240x160 8bpp with five labels on the left.
Measures each card's label boxes and colours from the original (outline = colour at the left edge of
the first label stroke, body = commonest colour enclosed), erases by copying the card's own
background from the same rows one period to the right, and writes a redraw spec.
usage: cardlabels.py OUT.json"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

CARDS = ['0b0fa58', '0b12550', '0b14bc4', '0b1815c', '0b1ae5c', '0b1e6f8', '0b215d4', '0b25338',
         '0b274d8', '0b2be2c', '0b2fbb8', '0b32c64']
LABELS = ['Name', 'Shop', 'Best Shop Points', 'Title', 'Total W/L']
# label bands (y0, y1) and right edge of the Japanese ink, measured on 0b0fa58
BANDS = [(21, 36), (42, 57), (64, 79), (85, 100), (107, 122)]
XR = [42, 42, 110, 77, 75]


def main():
    out = []
    ref = redraw.load('0b0fa58_240x160')[0]
    for c in CARDS:
        name = c + '_240x160'
        px, _ = redraw.load(name)
        # outline colour: dominant colour in the label band that differs from rows of the background
        band = collections.Counter(px[y][x] for y0, y1 in BANDS for y in range(y0, y1) for x in range(16, 40))
        bg = collections.Counter(px[y][x] for y0, y1 in BANDS for y in range(y0, y1) for x in range(150, 174))
        ink = [i for i, _ in (band - bg).most_common(4)]
        # body = brightest of the ink colours, outline = darkest
        pal = redraw.load(name)[1]
        lum = lambda i: sum(pal[i * 3:i * 3 + 3])
        ink.sort(key=lum)
        outline, body = ink[0], ink[-1]
        ops = []
        for (y0, y1), xr, t in zip(BANDS, XR, LABELS):
            # tile-aligned so the copied background reuses the card's existing tiles
            ops.append({'op': 'pfill', 'rect': [16, (y0 - 1) // 8 * 8, 119, (y1 + 1) // 8 * 8 + 7], 'period': 48})
            ops.append({'op': 'text', 'text': t, 'font': 'k12', 'rect': [16, y0, 150, y1 - 1], 'align': 'l',
                        'i': body, 'o': outline, 'o8': True, 'sp': 1, 'bold': 1})
        out.append({'name': name, 'ops': ops, '_colors': [body, outline]})
    json.dump(out, open(sys.argv[1], 'w'), indent=1)


if __name__ == '__main__':
    main()
