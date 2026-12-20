"""Render the 350 caption/lyric images (160x16, 4bpp) from the English caption text.
Text: tools/tlcheck.load_named('cap') (cap.tsv + review fixes). Output gfx/en/mbm/<off>_160x16.png.
Style measured from the originals: 1px white (14) glyph strokes, dark-blue (3) 8-way outline,
left-aligned at x=1, glyph top at y=4. Font: game k10 Latin, falls back to narrower fonts to fit.
usage: python3 -X utf8 tools/gfx/captions.py [--sheet OUT.png]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
import redraw

ROOT = redraw.ROOT
FONTS = [('k10', 1), ('k10', 0), ('h6x12', 1), ('h6x12', 0), ('h5x10', 0)]
NORM = {'～': '~', '〜': '~', '！': '!', '？': '?', '　': ' ', '…': '...', '“': '"', '”': '"', '’': "'", '‘': "'",
        '☆': '★'}  # the JA captions only use the filled star (ONLY★YOU, PARTY★NIGHT)


def texts():
    os.chdir(ROOT)
    import tlcheck
    en, _ = tlcheck.load_named('cap')
    return en


def render(off, text):
    name = '%07x_160x16' % off
    text = ''.join(NORM.get(c, c) for c in text)
    for font, sp in FONTS:
        px = [[0] * 160 for _ in range(16)]
        top = 4 if font == 'k10' else 2
        o = dict(op='text', text=text, font=font, rect=[0, top - 1, 159, 15], i=14, o=3, o8=True,
                 align='l', valign='t', sp=sp, trim=False)
        try:
            m, _ = redraw.render_line(text, font, sp)
        except KeyError as e:
            print('  missing glyph', name, e)
            continue
        if len(m[0]) + 2 <= 160:
            redraw.op_text(px, dict(o, rect=[0, top - 1, 159, top + len(m)]))
            return name, px, font
    raise RuntimeError('caption does not fit: %s %r' % (name, text))


def main():
    idx = json.load(open(os.path.join(ROOT, 'ref', 'captions_index.json')))
    en = texts()
    pal = redraw.load('%07x_160x16' % int(idx[0]['offset_hex'], 16))[1]
    names, missing = [], []
    for e in idx:
        k = 'cap:%03d' % e['index']
        if k not in en or not en[k].strip():
            missing.append(k)
            continue
        name, px, font = render(int(e['offset_hex'], 16), en[k].strip())
        if font != 'k10':
            print('  %s uses %s: %s' % (k, font, en[k]))
        redraw.save(name, px, pal)
        names.append(name)
    print('captions drawn', len(names), 'missing', missing)
    if '--sheet' in sys.argv:
        out = sys.argv[sys.argv.index('--sheet') + 1]
        for k in range(0, len(names), 50):
            redraw.compare(names[k:k + 50], out.replace('.png', '_%03d.png' % k))


if __name__ == '__main__':
    main()
