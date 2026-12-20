"""Title START bell (FA686C): hand-drawn A and R after redraw.py titlestart.json. The bell is drawn
with an affine OBJ that pulses in size, so a 1-px counter or a 1-px gap vanishes on some frames:
the font R read as "K" and the A's counter was a 1x2 dot. Both letters are redrawn with 2-px
strokes and 3x3 counters (R: closed bowl, short diagonal leg), white outline (6) around the fill,
outer ring (12) elsewhere in the letter's cell. Idempotent: it repaints whole cells.
usage: startfix.py   (edits gfx/en/obj/FA686C_64x64.png in place; run after redraw.py)"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PNG = os.path.join(ROOT, 'gfx', 'en', 'obj', 'FA686C_64x64.png')
Y0 = 29  # first fill row; cells span Y0-1 .. Y0+11 (outline rows included)
# fill shapes (7 wide x 11 tall); '#' = fill
A = ["..###..",
     ".#####.",
     "##ooo##",
     "##ooo##",
     "##ooo##",
     "#######",
     "#######",
     "##...##",
     "##...##",
     "##...##",
     "##...##"]
R = ["######.",
     "#######",
     "##ooo##",
     "##ooo##",
     "##ooo##",
     "#######",
     "######.",
     "##.##..",
     "##..##.",
     "##..##.",
     "##...##"]
# letter -> first fill column (cell = col-1 .. col+7)
LETTERS = [(A, 28), (R, 37)]
# top band 4, not the font's 5: 5 is almost the outline white, so the A's apex vanished (read "H")
GRAD = {29: 4, 30: 4, 31: 4, 32: 3, 33: 3, 34: 3, 35: 2, 36: 2, 37: 2, 38: 1, 39: 1}


def paint(a, shape, x0):
    h, w = len(shape), len(shape[0])
    fill = np.zeros((h + 2, w + 2), bool)
    hole = np.zeros((h + 2, w + 2), bool)
    for r, row in enumerate(shape):
        for c, v in enumerate(row):
            fill[r + 1, c + 1] = v == '#'
            hole[r + 1, c + 1] = v == 'o'
    for r in range(h + 2):
        for c in range(w + 2):
            y, x = Y0 - 1 + r, x0 - 1 + c
            if fill[r, c]:
                a[y, x] = GRAD[y]
            else:
                near = hole[r, c] or fill[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2].any()
                a[y, x] = 6 if near else 12


def main():
    im = Image.open(PNG)
    a = np.array(im)
    for shape, x0 in LETTERS:
        paint(a, shape, x0)
    band = a[Y0:Y0 + 3, 8:56]  # same top band for S and T
    band[band == 5] = 4
    out = Image.fromarray(a, 'P')
    out.putpalette(im.getpalette())
    out.save(PNG)


if __name__ == '__main__':
    main()
