"""Extract every MBM image of the Japanese ROM to work/gfx/ja/mbm/<off>_<w>x<h>.png (indexed,
original palette) and an index TSV. Contact sheets per id range in work/gfx/sheets/.
usage: python3 tools/gfx/extract.py [--sheets]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbm

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
OUT = os.path.join(ROOT, 'work', 'gfx', 'ja', 'mbm')


def name(im):
    return '%07x_%dx%d' % (im['off'], im['w'], im['h'])


def sheet(paths, out, cols=8, cell=128):
    from PIL import Image, ImageDraw
    rows = (len(paths) + cols - 1) // cols
    S = Image.new('RGB', (cols * cell, rows * (cell + 10)), (40, 40, 60))
    dr = ImageDraw.Draw(S)
    for i, p in enumerate(paths):
        im = Image.open(p).convert('RGB')
        sc = max(1, min(cell // im.width, cell // im.height))
        im = im.resize((im.width * sc, im.height * sc), Image.NEAREST)
        im.thumbnail((cell, cell))
        x, y = (i % cols) * cell, (i // cols) * (cell + 10)
        S.paste(im, (x, y + 10))
        dr.text((x + 1, y), os.path.basename(p)[:7], fill=(255, 255, 0))
    S.save(out)


def main():
    d = open(mbm.ROM_JA, 'rb').read()
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for o in mbm.all_mbm(d):
        im = mbm.read_mbm(d, o)
        n = name(im)
        p = os.path.join(OUT, n + '.png')
        if not os.path.exists(p):
            mbm.to_png(im, p)
        m = im['mcm']
        rows.append('\t'.join(map(str, [n, hex(o), im['w'], im['h'], im['bpp'], im['flags'],
                                         m['outer'], m['inner'], len(m['ptrs']), sum(m['used'])])))
    with open(os.path.join(ROOT, 'work', 'gfx', 'ja', 'mbm_index.tsv'), 'w') as f:
        f.write('name\toff\tw\th\tbpp\tflags\touter\tinner\tsections\tbytes\n' + '\n'.join(rows) + '\n')
    print(len(rows), 'images')
    if '--sheets' in sys.argv:
        sd = os.path.join(ROOT, 'work', 'gfx', 'sheets', 'all')
        os.makedirs(sd, exist_ok=True)
        files = sorted(os.listdir(OUT))
        for k in range(0, len(files), 64):
            sheet([os.path.join(OUT, f) for f in files[k:k + 64]], os.path.join(sd, 'all_%04d.png' % k))


if __name__ == '__main__':
    main()
