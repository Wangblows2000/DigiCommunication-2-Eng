"""Montage images side by side with labels. usage: montage.py OUT.png [--zoom N] [--cols N] IMG..."""
import os
import sys
from PIL import Image, ImageDraw


def main():
    a = sys.argv[1:]
    out = a.pop(0)
    zoom, cols = 1, 4
    if '--zoom' in a:
        i = a.index('--zoom'); zoom = int(a[i + 1]); del a[i:i + 2]
    if '--cols' in a:
        i = a.index('--cols'); cols = int(a[i + 1]); del a[i:i + 2]
    ims = [Image.open(p).convert('RGB') for p in a]
    cw = max(i.width for i in ims) * zoom + 4
    ch = max(i.height for i in ims) * zoom + 12
    cols = min(cols, len(ims))
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cw * cols, ch * rows), (255, 0, 255))
    dr = ImageDraw.Draw(S)
    for k, (p, im) in enumerate(zip(a, ims)):
        x, y = (k % cols) * cw, (k // cols) * ch
        S.paste(im.resize((im.width * zoom, im.height * zoom), Image.NEAREST), (x, y + 12))
        dr.text((x, y), os.path.basename(p)[:28], fill=(255, 255, 255))
    S.save(out)


if __name__ == '__main__':
    main()
