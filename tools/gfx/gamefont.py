"""The game's MFM fonts (this ROM). load(name) -> (w, h, {code: rows}); glyph(name, ch) -> (rows, adv).
CLI: gamefont.py OUTDIR  -> sheet PNG per font."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbm

FONTS = {'g40': 0xd7e668, 'n5x10a': 0xd80f58, 'n4x8a': 0xd811d8, 'n5x10b': 0xd81580,
         'g8x16': 0xd81758, 'g12x16': 0xd823ec, 'k10': 0xd83730, 'k12': 0xda8dd4,
         'h5x10': 0xdd514c, 'h6x12': 0xdd58e0, 'h4x8': 0xdd61b4, 'k8': 0xdd6808,
         'n5x10c': 0xdd79d0}
_rom = None
_cache = {}


def load(name):
    global _rom
    if name in _cache:
        return _cache[name]
    d = _rom = _rom or open(mbm.ROM_JA, 'rb').read()
    off = FONTS[name]
    w, h, flag = d[off + 5], d[off + 6], d[off + 7]
    n, size = struct.unpack('<HH', d[off + 8:off + 12])
    data = struct.unpack('<I', d[off + 16:off + 20])[0] - 0x8000000
    g = {}
    for i in range(n):
        p = data + i * size
        code = struct.unpack('<H', d[p:p + 2])[0]
        raw = d[p + 2:p + size]
        rows = []
        for y in range(h):
            r = []
            for x in range(w):
                if flag & 0x10:
                    bpr = (w + 1) // 2
                    q = y * bpr + x // 2
                    b = raw[q] if q < len(raw) else 0
                    r.append((b >> 4) if x & 1 else (b & 15))
                else:
                    bpr = (w + 7) // 8
                    q = y * bpr + x // 8
                    b = raw[q] if q < len(raw) else 0
                    r.append(1 if b & (0x80 >> (x % 8)) else 0)
            rows.append(r)
        g[code] = rows
    _cache[name] = (w, h, g)
    return _cache[name]


def code_of(name, ch):
    w, h, g = load(name)
    try:
        ch.encode('cp932')
    except UnicodeEncodeError:
        return None
    for enc in ([ch.encode('cp932')] if ord(ch) > 0x7f else
                [bytes([ord(ch)]), chr(ord(ch) + 0xFEE0).encode('cp932') if 0x21 <= ord(ch) <= 0x7e else b'\x81\x40']):
        c = enc[0] | (enc[1] << 8) if len(enc) == 2 else enc[0]
        c2 = (enc[0] << 8 | enc[1]) if len(enc) == 2 else enc[0] << 8
        for k in (c, c2):
            if k in g:
                return k
    return None


def glyph(name, ch, prop=True):
    w, h, g = load(name)
    k = code_of(name, ch)
    if k is None:
        raise KeyError('%s: no glyph %r' % (name, ch))
    rows = [[1 if v else 0 for v in r] for r in g[k]]
    if not prop:
        return rows, w
    cols = [x for x in range(w) if any(r[x] for r in rows)]
    if not cols:
        sp = max(2, w // 3)
        return [[0] * sp for _ in rows], sp
    return [r[cols[0]:cols[-1] + 1] for r in rows], cols[-1] - cols[0] + 1


if __name__ == '__main__':
    from PIL import Image
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in FONTS:
        w, h, g = load(name)
        codes = sorted(g)[:600]
        cols = 32
        im = Image.new('L', (cols * (w + 1), ((len(codes) + cols - 1) // cols) * (h + 1)), 40)
        for i, c in enumerate(codes):
            for y, r in enumerate(g[c]):
                for x, v in enumerate(r):
                    if v:
                        im.putpixel(((i % cols) * (w + 1) + x, (i // cols) * (h + 1) + y), 255 if v == 1 else 60 + v * 12)
        im.save(os.path.join(out, name + '.png'))
        print(name, w, h, len(g), ' '.join('%x' % c for c in sorted(g)[:6]))
