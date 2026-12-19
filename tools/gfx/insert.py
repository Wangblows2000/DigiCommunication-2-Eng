"""Insert English graphics into a ROM.

apply(rom: bytearray) -> list[str]   (called by the main build)
CLI: python3 tools/gfx/insert.py IN.gba OUT.gba

Inputs (committed):
  gfx/en/mbm/<off>_<w>x<h>.png   indexed PNG in the original palette, one per MBM image
  gfx/en/obj/<OFF>_<w>x<h>.png   raw 4bpp OBJ sprites (1D tile order), palette indices 0-15
MBM tiles are re-encoded with the block's own MCM pipeline (outer/inner codec, 0x1000 chunks).
A chain that fits its original slot is rewritten in place; otherwise its sections move to the
graphics region GFX_LO..GFX_HI and the MCM section pointers are repointed (runtime-proven:
docs/re/graphics.md). Tilemaps are rewritten in place (same entry count). Fails loudly.
"""
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbm

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
GFX_LO, GFX_HI = 0x1800000, 0x2000000
_ja = None


def ja():
    global _ja
    if _ja is None:
        _ja = open(mbm.ROM_JA, 'rb').read()
    return _ja


class Alloc:
    def __init__(self, rom):
        self.rom = rom
        self.p = GFX_LO
        # resume after anything already placed in the region (non-0xFF)
        if len(rom) > GFX_LO:
            q = len(rom)
            while q > GFX_LO and rom[q - 1] == 0xFF:
                q -= 1
            self.p = max(GFX_LO, (q + 3) & ~3)

    def take(self, n):
        if len(self.rom) < GFX_HI:
            self.rom.extend(b'\xff' * (GFX_HI - len(self.rom)))
        a = self.p
        if a + n > GFX_HI:
            raise RuntimeError('graphics region full')
        self.p = (a + n + 3) & ~3
        return a


def map_users(d):
    users = {}
    for o in mbm.all_mbm(d):
        if d[o + 4] & 4:
            users.setdefault(mbm.u32(d, o + 20), []).append(o)
    return users


def insert_mbm(rom, path, alloc, log, shared):
    name = os.path.splitext(os.path.basename(path))[0]
    off = int(name.split('_')[0], 16)
    J = ja()
    if rom[off:off + 24 + 20] != J[off:off + 24 + 20]:
        raise RuntimeError('%s: MBM/MCM header in input ROM differs from the original' % name)
    img = mbm.read_mbm(J, off)
    if '%dx%d' % (img['w'], img['h']) != name.split('_')[1]:
        raise RuntimeError('%s: size mismatch' % name)
    px = mbm.png_indices(path)
    if len(px) != img['h'] or len(px[0]) != img['w']:
        raise RuntimeError('%s: PNG size' % name)
    if img['bpp'] == 4 and not img['tilemap'] and any(v > 15 for r in px for v in r):
        raise RuntimeError('%s: linear 4bpp image uses index > 15' % name)
    data, tm = mbm.from_indices(img, px)
    m = img['mcm']
    if data == m['data'] and (tm is None or tm == img['tilemap']):
        return
    secs = []
    for k, p in enumerate(m['ptrs']):
        raw = data[k * m['chunk']:(k + 1) * m['chunk']]
        s = mbm.encode_section(raw, m['outer'], m['inner'], J[p:p + m['used'][k]] if m['outer'] == 3 else None)
        secs.append(s + b'\0' * (-len(s) % 4))
    # physical slot of the chain: contiguous sections from ptrs[0]
    contiguous = all(m['ptrs'][k + 1] == (m['ptrs'][k] + m['used'][k] + 3) & ~3 for k in range(len(m['ptrs']) - 1))
    start = m['ptrs'][0]
    end = mbm.slot_end(J, m['ptrs'][-1], m['used'][-1])
    if img['tilemap']:
        mp = img['map_ptr']
        if start < mp < end:
            end = mp
    need = sum(len(s) for s in secs)
    hdr = m['off']
    if contiguous and need <= end - start:
        at = start
        for k, s in enumerate(secs):
            rom[at:at + len(s)] = s
            struct.pack_into('<I', rom, hdr + 20 + 4 * k, at + mbm.BASE)
            at += len(s)
        rom[at:end] = b'\0' * (end - at)
        where = 'in place %d/%d' % (need, end - start)
    else:
        at = alloc.take(need)
        base = at
        for k, s in enumerate(secs):
            rom[at:at + len(s)] = s
            struct.pack_into('<I', rom, hdr + 20 + 4 * k, at + mbm.BASE)
            at += len(s)
        where = 'moved to 0x%X (%d > slot %d)' % (base, need, end - start)
    if tm is not None and tm != img['tilemap']:
        users = shared.get(img['map_ptr'] + mbm.BASE, [])
        if len(users) > 1:
            # tilemap shared with another image: give this one its own copy
            a = alloc.take(len(tm) * 2)
            struct.pack_into('<I', rom, off + 20, a + mbm.BASE)
            mp = a
            where += ', own tilemap 0x%X' % a
        else:
            mp = img['map_ptr']
        for i, e in enumerate(tm):
            struct.pack_into('<H', rom, mp + 2 * i, e)
    # verify by decoding back from the ROM
    chk = mbm.read_mbm(rom, off)
    if chk['mcm']['data'] != data or (tm is not None and chk['tilemap'] != tm):
        raise RuntimeError('%s: read-back mismatch' % name)
    log.append('mbm %s %s' % (name, where))


def insert_obj(rom, path, log):
    name = os.path.splitext(os.path.basename(path))[0]
    off = int(name.split('_')[0], 16)
    w, h = map(int, name.split('_')[1].split('x'))
    px = mbm.png_indices(path)
    assert len(px) == h and len(px[0]) == w, name
    b = b''.join(mbm.tile_bytes(px, tx * 8, ty * 8, 4) for ty in range(h // 8) for tx in range(w // 8))
    if rom[off:off + len(b)] != ja()[off:off + len(b)]:
        raise RuntimeError('%s: input ROM bytes differ from the original' % name)
    rom[off:off + len(b)] = b
    log.append('obj %s' % name)


def apply(rom):
    log = []
    alloc = Alloc(rom)
    shared = map_users(ja())
    for p in sorted(glob.glob(os.path.join(ROOT, 'gfx', 'en', 'mbm', '*.png'))):
        insert_mbm(rom, p, alloc, log, shared)
    for p in sorted(glob.glob(os.path.join(ROOT, 'gfx', 'en', 'obj', '*.png'))):
        insert_obj(rom, p, log)
    import font4
    log += font4.apply(rom)
    moved =sum(1 for l in log if 'moved' in l)
    log.append('gfx: %d items, %d relocated, region used to 0x%X' % (len(log), moved, alloc.p))
    return log


def main():
    src, dst = sys.argv[1:3]
    rom = bytearray(open(src, 'rb').read())
    log = apply(rom)
    for l in log:
        print(l)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    open(dst, 'wb').write(rom)


if __name__ == '__main__':
    main()
