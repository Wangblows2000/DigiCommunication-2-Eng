"""4bpp MFM fonts (flags 0x10): glyph = u16 BE code + w*h/2 bytes of GBA 4bpp tiles, tiles in
1D order (columns of 8 px, rows of 8 px). Used for the board HUD labels (0xD81758 8x16: the
status words above characters, docs/re/graphics.md).

  python3 tools/gfx/font4.py extract HDR PALSET BANK OUT.png   strip of all glyphs (indexed PNG)
Insert: insert.py calls apply(rom) for every gfx/en/font4/<HDR>.png (same strip layout).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
EN = os.path.join(ROOT, 'gfx', 'en', 'font4')


def info(rom, hdr):
    w, h = rom[hdr + 5], rom[hdr + 6]
    n, sz = struct.unpack_from('<HH', rom, hdr + 8)
    data = struct.unpack_from('<I', rom, hdr + 16)[0] - 0x08000000
    return w, h, n, sz, data


def glyph_px(rom, p, w, h):
    tw = w // 8
    px = [[0] * w for _ in range(h)]
    for t in range(tw * (h // 8)):
        tx, ty = t % tw, t // tw
        for k in range(32):
            b = rom[p + t * 32 + k]
            y, x = k // 4, (k % 4) * 2
            px[ty * 8 + y][tx * 8 + x] = b & 15
            px[ty * 8 + y][tx * 8 + x + 1] = b >> 4
    return px


def glyph_bytes(px, w, h):
    tw = w // 8
    out = bytearray()
    for t in range(tw * (h // 8)):
        tx, ty = t % tw, t // tw
        for k in range(32):
            y, x = k // 4, (k % 4) * 2
            out.append(px[ty * 8 + y][tx * 8 + x] | (px[ty * 8 + y][tx * 8 + x + 1] << 4))
    return bytes(out)


def extract(rom, hdr, pal_rgb, out):
    from PIL import Image
    w, h, n, sz, data = info(rom, hdr)
    im = Image.new('P', (w * n, h))
    flat = list(pal_rgb)
    im.putpalette([c for rgb in flat for c in rgb] if isinstance(flat[0], tuple) else flat)
    for g in range(n):
        px = glyph_px(rom, data + g * sz + 2, w, h)
        for y in range(h):
            for x in range(w):
                im.putpixel((g * w + x, y), px[y][x])
    im.save(out)


def apply(rom):
    from PIL import Image
    log = []
    if not os.path.isdir(EN):
        return log
    for f in sorted(os.listdir(EN)):
        if not f.endswith('.png'):
            continue
        hdr = int(f[:-4], 16)
        w, h, n, sz, data = info(rom, hdr)
        im = Image.open(os.path.join(EN, f))
        assert im.mode == 'P' and im.size == (w * n, h), (f, im.mode, im.size)
        changed = 0
        for g in range(n):
            px = [[im.getpixel((g * w + x, y)) for x in range(w)] for y in range(h)]
            assert all(v < 16 for r in px for v in r), f
            b = glyph_bytes(px, w, h)
            p = data + g * sz + 2
            if rom[p:p + len(b)] != b:
                rom[p:p + len(b)] = b
                changed += 1
        log.append('font4 %06X: %d glyphs changed' % (hdr, changed))
    return log


def main():
    a = sys.argv[1:]
    if a[0] == 'extract':
        import objlabels
        import mbm
        rom = open(mbm.ROM_JA, 'rb').read()
        extract(rom, int(a[1], 16), objlabels.pal_rgb(a[2], int(a[3])), a[4])
        print(a[4])


if __name__ == '__main__':
    main()
