"""Print an indexed PNG as a hex grid (one char per pixel) plus its first 16 palette colours.
usage: pxdump.py IMG.png [x0 y0 x1 y1]"""
import sys
from PIL import Image


def main():
    im = Image.open(sys.argv[1])
    w, h = im.size
    x0, y0, x1, y1 = (list(map(int, sys.argv[2:6])) if len(sys.argv) > 5 else [0, 0, w - 1, h - 1])
    p = im.getpalette()[:48]
    print(' '.join('%x=%02x%02x%02x' % (i, p[3 * i], p[3 * i + 1], p[3 * i + 2]) for i in range(16)))
    d = im.load()
    for y in range(y0, y1 + 1):
        print('%3d ' % y + ''.join('%x' % d[x, y] if d[x, y] else '.' for x in range(x0, x1 + 1)))


if __name__ == '__main__':
    main()
