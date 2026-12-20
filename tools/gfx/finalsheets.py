"""Final QA contact sheets: every redrawn image as a JA | EN pair, nearest zoom, labelled, grouped by
category -> work/gfx/sheets/final_<group>_NN.png.
Groups: screens (240x160, 2x), captions (160x16, 2x), wide (banners, logos, lists, 2x), small (MBM
up to 64x128, 3x), obj (raw OBJ labels, buttons, cards, stage tiles, 3x).
usage: finalsheets.py [GROUP ...] [--max-h PX]"""
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'work', 'gfx', 'sheets')


def items():
    g = {k: [] for k in ('screens', 'captions', 'wide', 'small', 'obj')}
    for d in ('mbm', 'obj'):
        for f in sorted(os.listdir(os.path.join(ROOT, 'gfx', 'en', d))):
            if not f.endswith('.png'):
                continue
            ja = os.path.join(ROOT, 'work', 'gfx', 'ja', d, f)
            en = os.path.join(ROOT, 'gfx', 'en', d, f)
            if not os.path.exists(ja):
                continue
            w, h = map(int, f[:-4].split('_')[1].split('x'))
            if d == 'obj':
                k = 'obj'
            elif (w, h) == (240, 160):
                k = 'screens'
            elif (w, h) == (160, 16):
                k = 'captions'
            elif w > 64 or h > 128:
                k = 'wide'
            else:
                k = 'small'
            g[k].append((f[:-4], ja, en))
    return g


ZOOM = {'screens': 2, 'captions': 2, 'wide': 2, 'small': 3, 'obj': 3}
MAXW = {'screens': 1000, 'captions': 1400, 'wide': 1400, 'small': 1400, 'obj': 1400}


def pair(ja, en, z, label):
    a = Image.open(ja).convert('RGBA')
    b = Image.open(en).convert('RGBA')
    bg = Image.new('RGBA', a.size, (255, 0, 255, 255))  # index 0 / transparent shows magenta
    a = Image.alpha_composite(bg, a).convert('RGB')
    b = Image.alpha_composite(bg, b).convert('RGB')
    a = a.resize((a.width * z, a.height * z), Image.NEAREST)
    b = b.resize((b.width * z, b.height * z), Image.NEAREST)
    c = Image.new('RGB', (a.width * 2 + 4, a.height + 12), (40, 40, 40))
    c.paste(a, (0, 12))
    c.paste(b, (a.width + 4, 12))
    ImageDraw.Draw(c).text((2, 0), label, fill=(255, 255, 0))
    return c


def pack(cells, maxw, maxh):
    sheets, row, rows = [], [], []

    def flush_rows():
        if rows:
            W = max(sum(c.width + 6 for c in r) for r in rows)
            H = sum(max(c.height for c in r) + 6 for r in rows)
            s = Image.new('RGB', (W, H), (20, 20, 20))
            y = 0
            for r in rows:
                x = 0
                for c in r:
                    s.paste(c, (x, y))
                    x += c.width + 6
                y += max(c.height for c in r) + 6
            sheets.append(s)
    h = 0
    for c in cells:
        if row and sum(x.width + 6 for x in row) + c.width > maxw:
            rh = max(x.height for x in row) + 6
            if rows and h + rh > maxh:
                flush_rows(); rows.clear(); h = 0
            rows.append(row); h += rh; row = []
        row.append(c)
    if row:
        rh = max(x.height for x in row) + 6
        if rows and h + rh > maxh:
            flush_rows(); rows.clear()
        rows.append(row)
    flush_rows()
    return sheets


def main():
    a = sys.argv[1:]
    maxh = 1000
    if '--max-h' in a:
        i = a.index('--max-h'); maxh = int(a[i + 1]); del a[i:i + 2]
    g = items()
    for k in a or list(g):
        cells = [pair(ja, en, ZOOM[k], n) for n, ja, en in g[k]]
        for i, s in enumerate(pack(cells, MAXW[k], maxh)):
            p = os.path.join(OUT, f'final_{k}_{i:02d}.png')
            s.save(p)
            print(p, s.size)


if __name__ == '__main__':
    main()
