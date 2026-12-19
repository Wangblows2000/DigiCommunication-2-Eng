#!/usr/bin/env python3
"""Find where a sprite's (or any VRAM range's) tiles come from: raw ROM, or inside a compressed
MCM block (MBM image or standalone MCM).

  python3 tools/gfx/qa/objsrc.py STATE.st ROM SPRITE_INDEX [SPRITE_INDEX ..]
Prints, per sprite, each 32-byte tile's hits: raw:<rom off> or mcm:<MCM off>+<byte off>.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbm  # noqa: E402
from oam import SIZES, dump  # noqa: E402

_cache = {}


def mcm_blocks(rom):
    if 'b' not in _cache:
        out = []
        i = rom.find(b'MCM\0')
        while i >= 0:
            if i % 4 == 0:
                try:
                    out.append((i, mbm.read_mcm(rom, i)['data']))
                except Exception:
                    pass
            i = rom.find(b'MCM\0', i + 1)
        _cache['b'] = out
    return _cache['b']


def find(rom, tile):
    hits = []
    r = rom.find(tile)
    if r >= 0:
        hits.append('raw:%X' % r)
    for off, data in mcm_blocks(rom):
        k = data.find(tile)
        if k >= 0:
            hits.append('mcm:%X+%X' % (off, k))
    return hits


def main():
    st, romp = sys.argv[1:3]
    oam, obj, _ = dump(st, romp)
    rom = Path(romp).read_bytes()
    for s in map(int, sys.argv[3:]):
        a0, a1, a2 = (int.from_bytes(oam[s * 8 + k:s * 8 + k + 2], 'little') for k in (0, 2, 4))
        w, h = SIZES[((a0 >> 14) & 3, (a1 >> 14) & 3)]
        t0 = a2 & 0x3FF
        print('sprite %d %dx%d tile %#x' % (s, w, h, t0))
        for t in range(w * h // 64):
            tb = obj[(t0 + t) * 32:(t0 + t + 1) * 32]
            if any(tb):
                print('  tile %d: %s' % (t, ' '.join(find(rom, tb)[:4]) or '-'))


if __name__ == '__main__':
    main()
