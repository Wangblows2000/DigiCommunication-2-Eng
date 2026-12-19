#!/usr/bin/env python3
"""Poison MFM glyphs (fill solid) to prove which font draws a HUD string.

  python3 tools/gfx/qa/poison.py IN.gba OUT.gba HDR_HEX CHARS [HDR_HEX CHARS ...]
e.g. poison.py build/nyo_en.gba /tmp/p.gba 0xDA8DD4 日目
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fontsheet import load  # noqa: E402


def main():
    a = sys.argv[1:]
    rom = bytearray(Path(a[0]).read_bytes())
    for hdr, chars in zip(a[2::2], a[3::2]):
        hdr = int(hdr, 16)
        w, h, sz, bpr, glyphs = load(rom, hdr)
        for ch in chars:
            code = int.from_bytes(ch.encode("cp932"), "big")
            if code not in glyphs:
                print(f"{hdr:#x}: {ch} {code:#x} not in font")
                continue
            p = glyphs[code][0]
            rom[p + 2:p + sz] = b"\xff" * (sz - 2)
            print(f"{hdr:#x}: {ch} {code:#x} poisoned at {p:#x}")
    Path(a[1]).write_bytes(rom)


if __name__ == "__main__":
    main()
