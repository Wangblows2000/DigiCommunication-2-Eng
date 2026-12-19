"""Runtime proof that a relocated MCM chain is read through its section pointers:
copy MBM sections to 0x1800000, repoint, fill the old slot with 0xFF.
usage: reloc_test.py IN.gba OUT.gba OFF [OFF..]"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbm


def main():
    src, dst, *offs = sys.argv[1:]
    d = bytearray(open(src, 'rb').read())
    if len(d) < 0x2000000:
        d += b'\xff' * (0x2000000 - len(d))
    at = 0x1800000
    for o in offs:
        o = int(o, 16)
        im = mbm.read_mbm(d, o)
        m = im['mcm']
        for k, p in enumerate(m['ptrs']):
            n = m['used'][k]
            d[at:at + n] = d[p:p + n]
            struct.pack_into('<I', d, m['off'] + 20 + 4 * k, at + mbm.BASE)
            d[p:p + n] = b'\xff' * n
            at = (at + n + 3) & ~3
        print(hex(o), 'moved', len(m['ptrs']), 'sections')
    open(dst, 'wb').write(d)


if __name__ == '__main__':
    main()
