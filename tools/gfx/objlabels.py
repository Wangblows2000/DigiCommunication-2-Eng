"""Raw OBJ label sprites (no container): menu labels (64x32, two per 128x32 label) and card
labels (32x32 table 0xE6D04C, stride 0x204). Extract to work/gfx/ja/obj/<OFF>_<w>x<h>.png using
the OBJ palette bank dumped at run time (work/gfx/pal/<set>.pal = 0x05000000 1 KiB dump).
usage: objlabels.py extract"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbm

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'work', 'gfx', 'ja', 'obj')


def entries():
    menu = json.load(open(os.path.join(ROOT, 'ref', 'obj_labels', 'menu', 'manifest.json')))
    cards = json.load(open(os.path.join(ROOT, 'ref', 'obj_labels', 'cards', 'manifest.json')))
    ms = json.load(open(os.path.join(ROOT, 'ref', 'obj_labels', 'menu_spec.json')))
    out = []
    seen = set()
    for lab in ms['labels']:
        for k in ('left_hex', 'right_hex'):
            seen.add(int(lab[k], 16))
    for e in menu['entries']:
        seen.add(int(e['offset_hex'], 16))
    for o in sorted(seen):
        out.append(('menu', o, 64, 32))
    for e in cards['entries']:
        out.append(('card', int(e['offset_hex'], 16), 32, 32))
    return out


def pal_rgb(setname, bank=15):
    p = open(os.path.join(ROOT, 'work', 'gfx', 'pal', setname + '.pal'), 'rb').read()
    out = []
    for i in range(16):
        c = p[0x200 + bank * 32 + 2 * i] | (p[0x200 + bank * 32 + 2 * i + 1] << 8)
        out += mbm.rgb(c)
    return out + [0] * (768 - 48)


def to_png(rom, off, w, h, pal, path):
    from PIL import Image
    im = Image.new('P', (w, h))
    tw = w // 8
    data = rom[off:off + w * h // 2]
    pix = [0] * (w * h)
    for t in range(len(data) // 32):
        ty, tx = divmod(t, tw)
        for y in range(8):
            for x in range(8):
                b = data[t * 32 + y * 4 + x // 2]
                pix[(ty * 8 + y) * w + tx * 8 + x] = (b >> 4) if x & 1 else (b & 15)
    im.putdata(pix)
    im.putpalette(pal)
    im.save(path)


def main():
    rom = open(mbm.ROM_JA, 'rb').read()
    os.makedirs(OUT, exist_ok=True)
    pals = {'menu': pal_rgb('menu'), 'card': pal_rgb('card') if os.path.exists(
        os.path.join(ROOT, 'work', 'gfx', 'pal', 'card.pal')) else pal_rgb('menu')}
    n = 0
    for kind, o, w, h in entries():
        to_png(rom, o, w, h, pals[kind], os.path.join(OUT, '%06X_%dx%d.png' % (o, w, h)))
        n += 1
    print(n, 'obj sprites')


if __name__ == '__main__':
    main()
