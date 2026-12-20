"""Contact sheet pages of in-game proof shots (work/gfx/proof/*_en.png): 240x160 shots at 2x, larger
composites as they are (scaled down to fit the page width), labelled, shelf-packed.
usage: proofsheet.py OUTPREFIX [GLOB] [--w 1500] [--h 1000]  -> OUTPREFIX_00.png ..."""
import glob
import os
import sys

from PIL import Image, ImageDraw


def main():
    a = sys.argv[1:]
    W, H = 1500, 1000
    if '--w' in a:
        i = a.index('--w'); W = int(a[i + 1]); del a[i:i + 2]
    if '--h' in a:
        i = a.index('--h'); H = int(a[i + 1]); del a[i:i + 2]
    out = a[0]
    fs = sorted(glob.glob(a[1] if len(a) > 1 else 'work/gfx/proof/*_en.png'))
    ims = []
    for f in fs:
        im = Image.open(f).convert('RGB')
        if im.size == (240, 160):
            im = im.resize((480, 320), Image.NEAREST)
        if im.width > W:
            im = im.resize((W, im.height * W // im.width), Image.BILINEAR)
        if im.height > H - 12:
            im = im.resize((im.width * (H - 12) // im.height, H - 12), Image.BILINEAR)
        ims.append((os.path.basename(f), im))
    pages, cur, x, y, sh = [], [], 0, 0, 0
    for n, im in ims:
        w, h = im.width + 4, im.height + 14
        if x + w > W:
            x, y, sh = 0, y + sh, 0
        if y + h > H:
            pages.append(cur); cur, x, y, sh = [], 0, 0, 0
        cur.append((n, im, x, y))
        x += w
        sh = max(sh, h)
    if cur:
        pages.append(cur)
    for k, pg in enumerate(pages):
        S = Image.new('RGB', (W, max(y + im.height + 14 for _, im, _, y in pg)), (255, 0, 255))
        d = ImageDraw.Draw(S)
        for n, im, x, y in pg:
            d.text((x, y), n, fill=(255, 255, 255))
            S.paste(im, (x, y + 12))
        S.save('%s_%02d.png' % (out, k))
        print('%s_%02d.png' % (out, k), [n for n, *_ in pg])


if __name__ == '__main__':
    main()
