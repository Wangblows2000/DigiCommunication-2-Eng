"""Inspect an extracted image: palette and index histogram of a region, optional ASCII dump.
usage: peek.py NAME [x0 y0 x1 y1] [--ascii] [--en]"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw
import mbm


def main():
    a = sys.argv[1:]
    asc = '--ascii' in a
    d = redraw.EN if '--en' in a else redraw.JA
    a = [x for x in a if not x.startswith('--')]
    px, pal = redraw.load(a[0], d)
    h, w = len(px), len(px[0])
    x0, y0, x1, y1 = map(int, a[1:5]) if len(a) >= 5 else (0, 0, w - 1, h - 1)
    c = collections.Counter(px[y][x] for y in range(y0, y1 + 1) for x in range(x0, x1 + 1))
    for i, n in c.most_common():
        r, g, b = pal[i * 3:i * 3 + 3]
        print('%3d #%02x%02x%02x %d' % (i, r, g, b, n))
    if asc:
        keys = [i for i, _ in c.most_common()]
        sym = '.#*+=o%@x-:~abcdefghijklmnopqrstuvwyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
        print('legend', ' '.join('%s=%d' % (sym[k], i) for k, i in enumerate(keys[:len(sym)])))
        for y in range(y0, y1 + 1):
            print('%3d ' % y + ''.join(sym[keys.index(px[y][x])] if keys.index(px[y][x]) < len(sym) else '?' for x in range(x0, x1 + 1)))


if __name__ == '__main__':
    main()
