"""Zoomed crop(s) of extracted images, JA beside EN when present.
usage: zoom.py OUT.png ZOOM NAME:x0,y0,x1,y1 [NAME:..]   (NAME = work/gfx/ja/mbm stem)"""
import os
import sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw


def main():
    out, z = sys.argv[1], int(sys.argv[2])
    tiles = []
    for a in sys.argv[3:]:
        n, r = a.split(':') if ':' in a else (a, None)
        ims = []
        for d in (redraw.JA, redraw.EN):
            p = os.path.join(d, n + '.png')
            if os.path.exists(p):
                im = Image.open(p).convert('RGB')
                if r:
                    x0, y0, x1, y1 = map(int, r.split(','))
                    im = im.crop((x0, y0, x1 + 1, y1 + 1))
                ims.append(im.resize((im.width * z, im.height * z), Image.NEAREST))
        tiles.append(ims)
    W = max(sum(i.width + 6 for i in t) for t in tiles)
    H = sum(t[0].height + 6 for t in tiles)
    S = Image.new('RGB', (W, H), (255, 0, 255))
    y = 0
    for t in tiles:
        x = 0
        for i in t:
            S.paste(i, (x, y)); x += i.width + 6
        y += t[0].height + 6
    S.save(out)


if __name__ == '__main__':
    main()
