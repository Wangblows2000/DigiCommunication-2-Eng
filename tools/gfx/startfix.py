"""Title START bell (FA686C): hand-drawn R after redraw.py titlestart.json. The bell is drawn with an
affine OBJ that pulses in size; the font's R (diagonal leg, 1-px counter) read as "K" whenever a
column dropped. This R has a 2x2 counter and a straight leg, so it survives the scaling.
usage: startfix.py   (edits gfx/en/obj/FA686C_64x64.png in place; run after redraw.py)"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PNG = os.path.join(ROOT, 'gfx', 'en', 'obj', 'FA686C_64x64.png')
X0, Y0 = 36, 28
# o = outline (6), F = row-gradient fill, c = outer ring (12), . = keep
R = ["c666666c.",
     "6FFFFFF6c",
     "6FFFFFFF6",
     "6FFF66FF6",
     "6FFF66FF6",
     "6FFFFFFF6",
     "6FFFFFF6c",
     "6FFF6FFF6",
     "6FFF6FFF6",
     "6FFF6FFF6",
     "6FFF6FFF6",
     "6FFF6FFF6",
     "c666c666c"]
GRAD = {28: 5, 29: 5, 30: 5, 31: 5, 32: 3, 33: 3, 34: 3, 35: 2, 36: 2, 37: 2, 38: 1, 39: 1, 40: 1}


def main():
    im = Image.open(PNG)
    a = np.array(im)
    for r, row in enumerate(R):
        y = Y0 + r
        for c, v in enumerate(row):
            if v == '.':
                continue
            a[y, X0 + c] = {'6': 6, 'c': 12, 'F': GRAD[y]}[v]
    for y in range(Y0, Y0 + len(R)):  # outer ring between the R's leg and the T
        if a[y, X0 + 9] not in (6, 12) and a[y, X0 + 8] == 6:
            a[y, X0 + 9] = 12
    out = Image.fromarray(a, 'P')
    out.putpalette(im.getpalette())
    out.save(PNG)


if __name__ == '__main__':
    main()
