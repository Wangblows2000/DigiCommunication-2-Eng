"""MBM image / MCM container read + write for DigiCommunication Nyo.

MBM +0 'MBM\\0' +4 flags (bit2 tilemapped) +5 bpp +6 w +8 h +10 pal entries +12 map entries
    +14 tile count +16 pal ptr +20 tilemap ptr (raw u16 entries) +24 MCM (tiles)
MCM +0 'MCM\\0' +4 total size +8 chunk (0x1000) +12 section count +16 outer codec
    +17 inner codec (0 none, 1 RLE, 2 LZ77) +20.. section ptrs.
Outer codec 0 raw / 1 RLE / 2 LZ77 / 3 Huffman; with outer 3, inner codec applied first.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gbacomp as C

ROM_JA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rom',
                      'DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba')
BASE = 0x08000000
TAGS = (b'MBM\0', b'MCM\0', b'MFM\0', b'DMS\0', b'DSC\0', b'MRM\0')


def u16(d, o): return struct.unpack_from('<H', d, o)[0]
def u32(d, o): return struct.unpack_from('<I', d, o)[0]


def read_mcm(d, off):
    assert d[off:off + 4] == b'MCM\0', 'no MCM at 0x%X' % off
    size, chunk, n = struct.unpack_from('<III', d, off + 4)
    outer, inner = d[off + 16], d[off + 17]
    ptrs = [u32(d, off + 20 + 4 * i) - BASE for i in range(n)]
    secs, used, heads = [], [], []
    left = size
    for p in ptrs:
        want = min(chunk, left)
        if outer == 0:
            raw, c = bytes(d[p:p + want]), want
            h = None
        else:
            exp = {1: 0x30, 2: 0x10, 3: 0x20}[outer]
            assert d[p] & 0xF0 == exp, 'MCM 0x%X sec 0x%X hdr %02X' % (off, p, d[p])
            raw, c = C.decode(d, p)
            h = d[p]
            if outer == 3 and inner:
                assert (raw[0] & 0xF0) == {1: 0x30, 2: 0x10}[inner]
                raw, _ = C.decode(raw, 0)
        assert len(raw) == want, (hex(off), len(raw), want)
        secs.append(raw); used.append(c); heads.append(h)
        left -= want
    return dict(off=off, size=size, chunk=chunk, outer=outer, inner=inner, ptrs=ptrs,
                used=used, heads=heads, data=b''.join(secs), hdr_len=20 + 4 * n)


def read_mbm(d, off):
    assert d[off:off + 4] == b'MBM\0', 'no MBM at 0x%X' % off
    flags, bpp = d[off + 4], d[off + 5]
    w, h, npal, nmap, ntiles = struct.unpack_from('<HHHHH', d, off + 6)
    pal_ptr, map_ptr = u32(d, off + 16) - BASE, u32(d, off + 20) - BASE
    pal = [u16(d, pal_ptr + 2 * i) for i in range(npal)]
    tm = None
    if flags & 4:
        tm = [u16(d, map_ptr + 2 * i) for i in range((w // 8) * (h // 8))]
    m = read_mcm(d, off + 24)
    return dict(off=off, flags=flags, bpp=bpp, w=w, h=h, npal=npal, nmap=nmap, ntiles=ntiles,
                pal_ptr=pal_ptr, map_ptr=map_ptr, pal=pal, tilemap=tm, mcm=m)


def all_mbm(d):
    out = []
    i = d.find(b'MBM\0')
    while i >= 0:
        if i % 4 == 0 and d[i + 24:i + 28] == b'MCM\0':
            out.append(i)
        i = d.find(b'MBM\0', i + 1)
    return out


def rgb(c):
    return ((c & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31)


def to_indices(img):
    """-> 2D list of palette indices (full index incl. bank for 4bpp tilemapped)."""
    w, h, bpp = img['w'], img['h'], img['bpp']
    tiles = img['mcm']['data']
    ts = 8 * bpp
    tw = w // 8
    px = [[0] * w for _ in range(h)]
    for ty in range(h // 8):
        for tx in range(tw):
            k = ty * tw + tx
            e = img['tilemap'][k] if img['tilemap'] else k
            t, xf, yf, pb = e & 0x3FF, e & 0x400, e & 0x800, e >> 12
            if bpp == 8:
                pb = 0
            base = t * ts
            for y in range(8):
                for x in range(8):
                    ix, iy = (x ^ 7) if xf else x, (y ^ 7) if yf else y
                    if bpp == 4:
                        q = base + iy * 4 + ix // 2
                        b = tiles[q] if q < len(tiles) else 0
                        v = ((b >> 4) if ix & 1 else (b & 15)) | (pb << 4)
                    else:
                        q = base + iy * 8 + ix
                        v = tiles[q] if q < len(tiles) else 0
                    px[ty * 8 + y][tx * 8 + x] = v
    return px


def palette_rgb(pal):
    out = []
    for c in pal[:256]:
        out += rgb(c)
    return out + [0] * (768 - len(out))


def to_png(img, path=None, px=None):
    from PIL import Image
    px = px or to_indices(img)
    im = Image.new('P', (img['w'], img['h']))
    im.putdata([v for row in px for v in row])
    im.putpalette(palette_rgb(img['pal']))
    if path:
        im.save(path)
    return im


def png_indices(path):
    from PIL import Image
    im = Image.open(path)
    assert im.mode == 'P', path
    w, h = im.size
    d = list(im.getdata())
    return [d[y * w:(y + 1) * w] for y in range(h)]


# ---------- encode ----------
def tile_bytes(px, x0, y0, bpp):
    b = bytearray()
    for y in range(8):
        row = px[y0 + y][x0:x0 + 8]
        if bpp == 4:
            for x in range(0, 8, 2):
                b.append((row[x] & 15) | ((row[x + 1] & 15) << 4))
        else:
            b.extend(row)
    return bytes(b)


def _flip(tb, bpp, xf, yf):
    rows = [tb[i * bpp:(i + 1) * bpp] for i in range(8)]
    if yf:
        rows = rows[::-1]
    if xf:
        if bpp == 4:
            rows = [bytes(((b & 15) << 4) | (b >> 4) for b in r[::-1]) for r in rows]
        else:
            rows = [r[::-1] for r in rows]
    return b''.join(rows)


def from_indices(img, px):
    """Build (tile data bytes, tilemap list or None) for an edited picture.
    Linear: tiles in raster order. Tilemapped: unchanged cells keep their tile; changed cells
    dedupe (with flips) against kept tiles and reuse freed slots. Tile count never grows."""
    w, h, bpp = img['w'], img['h'], img['bpp']
    tw, th = w // 8, h // 8
    ts = 8 * bpp
    orig = img['mcm']['data']
    if not img['tilemap']:
        data = b''.join(tile_bytes(px, tx * 8, ty * 8, bpp) for ty in range(th) for tx in range(tw))
        return data + orig[len(data):], None
    orig_px = to_indices(img)
    nt = len(orig) // ts
    tiles = [orig[i * ts:(i + 1) * ts] for i in range(nt)]
    used, changed = set(), []
    newmap = list(img['tilemap'])
    for k in range(tw * th):
        ty, tx = divmod(k, tw)
        if all(px[ty * 8 + y][tx * 8:tx * 8 + 8] == orig_px[ty * 8 + y][tx * 8:tx * 8 + 8] for y in range(8)):
            used.add(img['tilemap'][k] & 0x3FF)
        else:
            changed.append(k)
    free = [i for i in range(nt) if i not in used and i != 0]
    lookup = {}
    for i in sorted(used):
        for xf in (0, 1):
            for yf in (0, 1):
                lookup.setdefault(_flip(tiles[i], bpp, xf, yf), (i, xf, yf))
    for k in changed:
        ty, tx = divmod(k, tw)
        cell = [px[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8)]
        if bpp == 4:
            nz = {v >> 4 for v in cell if v & 15}
            if len(nz) > 1:
                raise ValueError('MBM 0x%X cell %d,%d mixes banks %s' % (img['off'], tx, ty, nz))
            pb = nz.pop() if nz else img['tilemap'][k] >> 12
        else:
            pb = img['tilemap'][k] >> 12
        tb = tile_bytes(px, tx * 8, ty * 8, bpp)
        if tb in lookup:
            i, xf, yf = lookup[tb]
        else:
            if not free:
                raise ValueError('MBM 0x%X out of tiles (%d)' % (img['off'], nt))
            i = free.pop(0); xf = yf = 0
            tiles[i] = tb
            used.add(i)
            for a in (0, 1):
                for b in (0, 1):
                    lookup.setdefault(_flip(tb, bpp, a, b), (i, a, b))
        newmap[k] = i | (xf << 10) | (yf << 11) | (pb << 12)
    data = b''.join(tiles)
    return data + orig[len(data):], newmap


def encode_section(raw, outer, inner, orig_stream=None):
    """Compress one chunk with the block's exact pipeline; smallest valid stream."""
    if outer == 0:
        return raw
    if outer == 1:
        return C.rle_encode(raw)
    if outer == 2:
        return C.lz77_encode(raw)
    mid = raw
    if inner == 1:
        mid = C.rle_encode(raw)
    elif inner == 2:
        mid = C.lz77_encode(raw)
    bits = orig_stream[0] & 0xF if orig_stream else 8
    cands = []
    if orig_stream is not None:
        tl = (orig_stream[4] + 1) * 2
        t = C.huff_encode(mid, bits, tree=orig_stream[4:4 + tl])
        if t:
            cands.append(t)
    t = C.huff_encode(mid, bits)  # keep the original symbol width (Korean patch: 4->8 bit broke a screen)
    if t:
        cands.append(t)
    best = min(cands, key=len)
    chk, _ = C.decode(best)
    if inner:
        chk, _ = C.decode(chk)
    assert chk == raw
    return best


def slot_end(d, p, used):
    """End of a stream's physical slot: consumed bytes aligned to 4, plus zero padding
    only when a known container tag follows."""
    e = (p + used + 3) & ~3
    q = e
    while q < len(d) and q - e < 0x800 and d[q:q + 4] == b'\0\0\0\0':
        q += 4
    if q > e and d[q:q + 4] in TAGS:
        return q
    return e
