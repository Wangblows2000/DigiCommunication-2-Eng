"""Zoomed sheet of OBJ label pairs/singles (JA beside EN when present).
usage: objsheet.py OUT.png ZOOM OFF[,OFF2] ...   (OFF hex; OFF2 = right half of a 128-wide label)"""
import os
import sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def find(d, off):
    if not os.path.isdir(d):
        return None
    for f in os.listdir(d):
        if f.upper().startswith(off.upper().zfill(6) + '_'):
            return os.path.join(d, f)


def label(d, offs):
    parts = [find(d, o) for o in offs]
    if not all(parts):
        return None
    ims = [Image.open(p).convert('RGB') for p in parts]
    W = sum(i.width for i in ims)
    out = Image.new('RGB', (W, ims[0].height))
    x = 0
    for i in ims:
        out.paste(i, (x, 0)); x += i.width
    return out


def main():
    out, z = sys.argv[1], int(sys.argv[2])
    rows = []
    for a in sys.argv[3:]:
        offs = a.split(',')
        ja = label(os.path.join(ROOT, 'work', 'gfx', 'ja', 'obj'), offs)
        en = label(os.path.join(ROOT, 'gfx', 'en', 'obj'), offs)
        rows.append((ja, en))
    W = max(j.width for j, _ in rows) * z * 2 + 8
    H = sum(j.height * z + 4 for j, _ in rows)
    S = Image.new('RGB', (W, H), (255, 0, 255))
    y = 0
    for j, e in rows:
        S.paste(j.resize((j.width * z, j.height * z), Image.NEAREST), (0, y))
        if e:
            S.paste(e.resize((e.width * z, e.height * z), Image.NEAREST), (j.width * z + 8, y))
        y += j.height * z + 4
    S.save(out)


if __name__ == '__main__':
    main()
