"""Zoomed crop with a coordinate grid (every 4 px faint, every 8 px labelled), JA above EN if present.
usage: gridzoom.py OUT.png ZOOM NAME x0 y0 x1 y1 [--en-only]"""
import os
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw


def one(path, r, z):
    im = Image.open(path).convert('RGB')
    x0, y0, x1, y1 = r
    im = im.crop((x0, y0, x1 + 1, y1 + 1))
    im = im.resize((im.width * z, im.height * z), Image.NEAREST)
    c = Image.new('RGB', (im.width + 24, im.height + 12), (255, 255, 255))
    c.paste(im, (24, 12))
    d = ImageDraw.Draw(c)
    for x in range(x0, x1 + 2):
        if x % 4 == 0:
            X = 24 + (x - x0) * z
            d.line([(X, 12), (X, c.height)], fill=(0, 255, 0) if x % 8 == 0 else (0, 120, 0))
            if x % 8 == 0:
                d.text((X + 1, 0), str(x), fill=(0, 0, 0))
    for y in range(y0, y1 + 2):
        if y % 4 == 0:
            Y = 12 + (y - y0) * z
            d.line([(24, Y), (c.width, Y)], fill=(0, 255, 0) if y % 8 == 0 else (0, 120, 0))
            if y % 8 == 0:
                d.text((0, Y + 1), str(y), fill=(0, 0, 0))
    return c


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    out, z, n = a[0], int(a[1]), a[2]
    r = list(map(int, a[3:7]))
    ims = []
    for d in ((redraw.EN,) if '--en-only' in sys.argv else (redraw.JA, redraw.EN)):
        p = os.path.join(d, n + '.png')
        if os.path.exists(p):
            ims.append(one(p, r, z))
    S = Image.new('RGB', (max(i.width for i in ims), sum(i.height + 6 for i in ims)), (255, 0, 255))
    y = 0
    for i in ims:
        S.paste(i, (0, y))
        y += i.height + 6
    S.save(out)


if __name__ == '__main__':
    main()
