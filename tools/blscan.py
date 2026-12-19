#!/usr/bin/env python3
"""Find Thumb BL calls to given ROM addresses.  usage: blscan.py ADDR [ADDR...] [--rom FILE] [--end HEX]"""
import argparse
from pathlib import Path

ROM = Path(__file__).resolve().parent.parent / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"


def bl_targets(rom: bytes, end: int):
    for i in range(0, min(end, len(rom)) - 4, 2):
        h1 = rom[i] | rom[i + 1] << 8
        if h1 & 0xF800 != 0xF000:
            continue
        h2 = rom[i + 2] | rom[i + 3] << 8
        if h2 & 0xF800 != 0xF800:
            continue
        off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
        if off & 0x400000:
            off -= 0x800000
        yield i, i + 4 + off


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("addr", nargs="+")
    ap.add_argument("--rom", default=str(ROM))
    ap.add_argument("--end", default="0xD00000")
    a = ap.parse_args()
    rom = Path(a.rom).read_bytes()
    want = {int(x, 16) & 0x1FFFFFE for x in a.addr}
    for src, dst in bl_targets(rom, int(a.end, 16)):
        if dst in want:
            print(f"{dst:#x} <- {src:#x}")


if __name__ == "__main__":
    main()
