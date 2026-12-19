#!/usr/bin/env python3
"""Find Thumb code comparing a register with several immediates close together.
usage: python3 tools/cmpscan.py 0x1a,0x0a [--win 0x200] [--lo 0] [--hi 0x200000]"""
import argparse
import struct
from pathlib import Path

ROM = Path(__file__).resolve().parent.parent / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("imms")
    ap.add_argument("--win", type=lambda x: int(x, 0), default=0x200)
    ap.add_argument("--lo", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--hi", type=lambda x: int(x, 0), default=0x200000)
    a = ap.parse_args()
    imms = [int(x, 0) for x in a.imms.split(",")]
    rom = ROM.read_bytes()
    hits = {i: [] for i in imms}
    for off in range(a.lo, a.hi, 2):
        h = struct.unpack_from("<H", rom, off)[0]
        if h >> 11 == 0b00101 and (h & 0xFF) in hits:  # CMP Rd, #imm8
            hits[h & 0xFF].append(off)
    first = imms[0]
    for o in hits[first]:
        if all(any(abs(p - o) <= a.win for p in hits[i]) for i in imms[1:]):
            print(f"{0x08000000 + o:#010x}")


if __name__ == "__main__":
    main()
