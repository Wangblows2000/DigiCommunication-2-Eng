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
import mbm
import redraw
import tilebudget

CARDS = ['0b0fa58', '0b12550', '0b14bc4', '0b1815c', '0b1ae5c', '0b1e6f8', '0b215d4', '0b25338',
         '0b274d8', '0b2be2c', '0b2fbb8', '0b32c64']
LABELS = ['Name', 'Shop', 'Best Shop Points', 'Title', 'Total W/L']
# label bands (y0, y1) and right edge of the Japanese ink, measured on 0b0fa58
BANDS = [(21, 36), (42, 57), (64, 79), (85, 100), (107, 122)]
XR = [42, 42, 110, 77, 75]
# cards with script lettering behind the lower labels -> extra ops after the labels (hidden letters)
PF_ORDER = {'0b1e6f8': [1, 2, 3, 4, 0]}  # row 1 repeats the least of the "...cocola" script
PF_NARROW = set()  # row 0's background source holds the "...cola" script
SCRIPT = {'0b1815c': [
    {'op': 'tilefill', 'rect': [52, 80, 80, 101], 'sample': [92, 80], 'period': [8, 22]},
    {'op': 'copy', 'rect': [85, 86, 89, 101], 'to': [80, 86]},  # first "l" = the second one
    {'op': 'aaline', 'paths': [[[64, 100], [71, 79], [78, 100]], [[66, 94], [76, 94]]], 'w': 1.8, 'i': 63},
]}


def main():
    out = []
    rom = open(mbm.ROM_JA, 'rb').read()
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
        img = mbm.read_mbm(rom, int(c, 16))
        # tile budget: try fill periods (a short period repeats the background stripes, so tiles
        # dedupe), then switch rows to tile-aligned pfill until it fits
        # npf = rows filled by pfill (motifs may repeat there): none, then one row (ordered by what
        # each costs on this card), then the top rows
        tries = [((), p, g) for g in (1, 0) for p in (48, 8, 16, 24, 96)] + \
            [((k,), 48, g) for g in (1, 0) for k in PF_ORDER.get(c, range(5))] + \
            [(tuple(range(n)), 48, 1) for n in range(2, 6)]
        for npf, per, grow in tries:
            ops = build(c, pal, lum, ink, outline, body, npf, per, grow)
            spec = {'name': name, 'ops': ops, '_colors': [body, outline]}
            nn, fr = tilebudget.need(img, redraw.apply(spec)[0])
            if nn <= fr:
                break
        out.append(spec)
    json.dump(out, open(sys.argv[1], 'w'), indent=1)


def build(c, pal, lum, ink, outline, body, npf, per, grow):
    ops = []
    for k, ((y0, y1), xr, t) in enumerate(zip(BANDS, XR, LABELS)):
            if k in npf and c not in SCRIPT:
                # tile-aligned so the copied background reuses the card's existing tiles
                # (PF_NARROW: only the tile columns under the Japanese label)
                x1 = (xr + 10) // 8 * 8 + 7 if c in PF_NARROW else 119
                ops.append({'op': 'pfill', 'rect': [16, (y0 - 1) // 8 * 8, x1, (y1 + 1) // 8 * 8 + 7],
                            'period': 48})
            elif c in SCRIPT and k >= 2:
                # script lettering in the background ("All games gather here."): erase only the label
                # footprint (outline + body) from the column above/below, keep the script around it
                ops.append({'op': 'erase', 'rect': [16, y0 - 2, xr + 6, y1 + 1], 'ink': [i for i in range(len(pal) // 3) if lum(i) < 240],
                            'grow': 2, 'dir': 'v'})
            else:
                # label footprint only (outline + body colours, dilated), from the same row one
                # background period to the right: the card's own motifs around the label stay put
                ops.append({'op': 'mfill', 'rect': [16, y0 - 2, xr + 10, y1 + 1], 'ink': ink,
                            'grow': grow, 'period': per})
            ops.append({'op': 'text', 'text': t, 'font': 'k12', 'rect': [16, y0, 150, y1 - 1], 'align': 'l',
                        'i': body, 'o': outline, 'o8': True, 'sp': 1, 'bold': 1})
    if c in SCRIPT:  # erases, then the repairs, then the labels on top
        ops = [o for o in ops if o['op'] != 'text'] + SCRIPT[c] + [o for o in ops if o['op'] == 'text']
    return ops


if __name__ == '__main__':
    main()
