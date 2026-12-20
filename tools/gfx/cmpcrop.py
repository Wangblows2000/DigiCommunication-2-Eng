"""JA | EN crop of one MBM picture side by side, nearest-neighbour zoom (image coordinates; add
--pic to use picture coordinates of the 240x160 wrapped scenery/CG, where picture row 0 = image
row 24). usage: cmpcrop.py OUT.png ZOOM NAME x0 y0 x1 y1 [--pic]"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def get(d, name, pic):
    im = Image.open(os.path.join(ROOT, d, name + '.png')).convert('RGB')
    if pic:
        im = Image.fromarray(np.roll(np.array(im), -24, axis=0))
    return im


def main():
    a = sys.argv[1:]
    pic = '--pic' in a
    a = [x for x in a if x != '--pic']
    out, z, name = a[0], int(a[1]), a[2]
    x0, y0, x1, y1 = map(int, a[3:7])
    ims = []
    for d in ('work/gfx/ja/mbm', 'gfx/en/mbm'):
        c = get(d, name, pic).crop((x0, y0, x1 + 1, y1 + 1))
        ims.append(c.resize((c.width * z, c.height * z), Image.NEAREST))
    w, h = ims[0].size
    o = Image.new('RGB', (w * 2 + 6, h), (255, 0, 255))
    o.paste(ims[0], (0, 0))
    o.paste(ims[1], (w + 6, 0))
    o.save(out)


if __name__ == '__main__':
    main()
