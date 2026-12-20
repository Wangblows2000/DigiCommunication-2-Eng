"""3x contact sheets of the unchanged non-240x160 MBM images (no gfx/en/mbm redraw), for the zoomed
Japanese-left re-read. Shelf-packed, at most PER images and MAXW x MAXH px per sheet, sorted by size.
usage: sweep3x.py [OUTDIR] [--zoom Z]  (default work/gfx/sheets/sweep3x) -> s3_NN.png + list.txt"""
import os
import sys
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
JA = os.path.join(ROOT, 'work', 'gfx', 'ja', 'mbm')
EN = os.path.join(ROOT, 'gfx', 'en', 'mbm')
PER, MAXW, MAXH = 30, 1600, 1600


def main():
    args = [a for a in sys.argv[1:]]
    z = 3
    if '--zoom' in args:
        i = args.index('--zoom')
        z = int(args[i + 1])
        del args[i:i + 2]
    out = args[0] if args else os.path.join(ROOT, 'work', 'gfx', 'sheets', 'sweep3x')
    os.makedirs(out, exist_ok=True)
    done = set(os.listdir(EN))
    todo = []
    for f in sorted(os.listdir(JA)):
        if not f.endswith('.png') or f in done:
            continue
        w, h = Image.open(os.path.join(JA, f)).size
        if (w, h) != (240, 160):
            todo.append((h, w, f))
    todo.sort()
    sheets, cur, x, y, rowh = [], [], 0, 0, 0
    for h, w, f in todo:
        cw, ch = w * z + 4, h * z + 14
        if x + cw > MAXW and cur:
            x, y, rowh = 0, y + rowh, 0
        if cur and (len(cur) >= PER or y + ch > MAXH):
            sheets.append(cur)
            cur, x, y, rowh = [], 0, 0, 0
        cur.append((f, x, y))
        x += cw
        rowh = max(rowh, ch)
    if cur:
        sheets.append(cur)
    with open(os.path.join(out, 'list.txt'), 'w') as lst:
        for n, items in enumerate(sheets):
            ims = {f: Image.open(os.path.join(JA, f)).convert('RGB') for f, _, _ in items}
            W = max(px + ims[f].width * z + 4 for f, px, _ in items)
            H = max(py + ims[f].height * z + 14 for f, _, py in items)
            S = Image.new('RGB', (W, H), (255, 0, 255))
            dr = ImageDraw.Draw(S)
            for f, px, py in items:
                im = ims[f]
                S.paste(im.resize((im.width * z, im.height * z), Image.NEAREST), (px, py + 12))
                dr.text((px, py), f.split('_')[0], fill=(255, 255, 255))
            name = 's3_%02d.png' % n
            S.save(os.path.join(out, name))
            lst.write('%s %s\n' % (name, ' '.join(f for f, _, _ in items)))
    print(len(todo), 'images,', len(sheets), 'sheets ->', out)


if __name__ == '__main__':
    main()
