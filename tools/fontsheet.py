#!/usr/bin/env python3
"""Render an MFM font from the ROM as a PNG sheet (16 glyphs per row).
usage: fontsheet.py HEADER_HEX OUT.png [--rom FILE] [--first N] [--count N]"""
import argparse
import struct
from pathlib import Path

from PIL import Image

ROM = Path(__file__).resolve().parent.parent / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"


def load(rom: bytes, hdr: int):
    """MFM header: 'MFM\\0' u8 ? u8 w u8 h u8 flags u16 n u16 entry_size ... u32 ptr@+16.
    Entry: u16 BE code + rows (1bpp, MSB first, ceil(w/8) bytes per row) when flags==0."""
    w, h, fl = rom[hdr + 5], rom[hdr + 6], rom[hdr + 7]
    n, sz = struct.unpack_from("<HH", rom, hdr + 8)
    data = struct.unpack_from("<I", rom, hdr + 16)[0] - 0x08000000
    bpr = (sz - 2) // h
    glyphs = {}
    for i in range(n):
        p = data + i * sz
        code = struct.unpack_from(">H", rom, p)[0]
        rows = []
        for y in range(h):
            v = int.from_bytes(rom[p + 2 + y * bpr:p + 2 + (y + 1) * bpr], "big")
            rows.append([(v >> (bpr * 8 - 1 - x)) & 1 for x in range(w)])
        glyphs[code] = (p, rows)
    return w, h, sz, bpr, glyphs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hdr")
    ap.add_argument("out")
    ap.add_argument("--rom", default=str(ROM))
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=512)
    a = ap.parse_args()
    rom = Path(a.rom).read_bytes()
    w, h, _, _, g = load(rom, int(a.hdr, 16))
    items = list(g.items())[a.first:a.first + a.count]
    cols = 16
    rows = (len(items) + cols - 1) // cols
    S = 3
    im = Image.new("RGB", ((w + 2) * cols * S, (h + 2) * rows * S), (40, 40, 60))
    px = im.load()
    for k, (code, (_, gl)) in enumerate(items):
        ox, oy = (k % cols) * (w + 2) + 1, (k // cols) * (h + 2) + 1
        for y in range(h):
            for x in range(w):
                c = (255, 255, 255) if gl[y][x] else (90, 90, 110)
                for dy in range(S):
                    for dx in range(S):
                        px[(ox + x) * S + dx, (oy + y) * S + dy] = c
    im.save(a.out)
    print(f"{len(items)} glyphs {w}x{h}; first code {items[0][0]:#x}")


if __name__ == "__main__":
    main()
