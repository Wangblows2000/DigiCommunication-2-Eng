"""Contact sheets of every extracted MBM image that has no English redraw (gfx/en/mbm), for the
full visual sweep. Groups by size so small images stay legible; each tile labelled with its name.
usage: sweep.py [OUTDIR]  (default work/gfx/sheets/sweep) -> sweep_<group>_<n>.png + list.txt"""
import os
import sys
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
JA = os.path.join(ROOT, 'work', 'gfx', 'ja', 'mbm')
EN = os.path.join(ROOT, 'gfx', 'en', 'mbm')


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work', 'gfx', 'sheets', 'sweep')
    os.makedirs(out, exist_ok=True)
    done = set(os.listdir(EN))
    todo = sorted(f for f in os.listdir(JA) if f.endswith('.png') and f not in done)
    groups = {'s': [], 'm': [], 'l': []}
    for f in todo:
        w, h = Image.open(os.path.join(JA, f)).size
        groups['s' if max(w, h) <= 64 else ('m' if max(w, h) <= 128 else 'l')].append(f)
    cfg = {'s': (2, 12, 48), 'm': (1, 8, 40), 'l': (1, 4, 16)}  # zoom, cols, per sheet
    with open(os.path.join(out, 'list.txt'), 'w') as lst:
        for g, files in groups.items():
            z, cols, per = cfg[g]
            for k in range(0, len(files), per):
                chunk = files[k:k + per]
                ims = [Image.open(os.path.join(JA, f)).convert('RGB') for f in chunk]
                cw = max(i.width for i in ims) * z + 6
                ch = max(i.height for i in ims) * z + 12
                c = min(cols, len(ims))
                S = Image.new('RGB', (cw * c, ch * ((len(ims) + c - 1) // c)), (255, 0, 255))
                dr = ImageDraw.Draw(S)
                for i, (f, im) in enumerate(zip(chunk, ims)):
                    x, y = (i % c) * cw, (i // c) * ch
                    S.paste(im.resize((im.width * z, im.height * z), Image.NEAREST), (x, y + 11))
                    dr.text((x, y), f[:7], fill=(255, 255, 255))
                name = 'sweep_%s_%02d.png' % (g, k // per)
                S.save(os.path.join(out, name))
                lst.write('%s %s\n' % (name, ' '.join(chunk)))
            print(g, len(files))


if __name__ == '__main__':
    main()
