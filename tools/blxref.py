#!/usr/bin/env python3
"""Find Thumb BL calls to a target address in the ROM.

  python3 tools/blxref.py 0x08041608 [--rom ROM]
"""
import argparse
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--rom")
    a = ap.parse_args()
    rom_path = Path(a.rom) if a.rom else next((ROOT / "rom").glob("*.gba"))
    rom = rom_path.read_bytes()
    tgt = int(a.target, 16) & ~1
    n = min(len(rom), 0x800000)  # code lives in the first 8 MiB
    for off in range(0, n - 4, 2):
        hi, lo = struct.unpack_from("<HH", rom, off)
        if hi & 0xF800 != 0xF000 or lo & 0xF800 != 0xF800:
            continue
        d = ((hi & 0x7FF) << 12) | ((lo & 0x7FF) << 1)
        if d & 0x400000:
            d -= 0x800000
        pc = 0x08000000 + off
        if pc + 4 + d == tgt:
            print(f"{pc:08x}")


if __name__ == "__main__":
    main()
