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


# fonts stored row-linear (not as 8x8 tiles) with this row stride in px: g12x16 digits (header
# width 12, 16x16 4bpp cells: results-screen Shop Points value)
LINEAR = {0xD823EC: 16}


# viewing palette when the in-game one is unknown: 0 magenta, 4 yellow (digit fill), c light, e
# dark outline, d shadow
GREY = [255, 0, 255] + [v for i in range(1, 16) for v in (i * 17, i * 17, i * 17)]
GREY[4 * 3:4 * 3 + 3] = [255, 230, 60]
GREY[12 * 3:12 * 3 + 3] = [255, 250, 200]
GREY[14 * 3:14 * 3 + 3] = [40, 40, 90]
GREY[13 * 3:13 * 3 + 3] = [120, 120, 150]
GREY += [0] * (768 - len(GREY))


def info(rom, hdr):
    w, h = rom[hdr + 5], rom[hdr + 6]
    w = LINEAR.get(hdr, w)
    n, sz = struct.unpack_from('<HH', rom, hdr + 8)
    data = struct.unpack_from('<I', rom, hdr + 16)[0] - 0x08000000
    return w, h, n, sz, data


def glyph_px(rom, p, w, h, linear=False):
    if linear:
        return [[(rom[p + (y * w + x) // 2] >> (4 * (x & 1))) & 15 for x in range(w)] for y in range(h)]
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


def glyph_bytes(px, w, h, linear=False):
    if linear:
        return bytes(px[y][x] | (px[y][x + 1] << 4) for y in range(h) for x in range(0, w, 2))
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
        px = glyph_px(rom, data + g * sz + 2, w, h, hdr in LINEAR)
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
            b = glyph_bytes(px, w, h, hdr in LINEAR)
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
        pal = GREY if a[2] == 'grey' else objlabels.pal_rgb(a[2], int(a[3]))
        extract(rom, int(a[1], 16), pal, a[4])
        print(a[4])


if __name__ == '__main__':
    main()
