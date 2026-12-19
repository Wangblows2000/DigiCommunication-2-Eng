#!/usr/bin/env python3
"""Dump a decoded MCM record as u16 words, with text records shown decoded.
usage: python -X utf8 tools/dumprec.py <record hex> [--raw]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import codec  # noqa: E402

ROM = Path(__file__).resolve().parent.parent / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"


def main():
    rom = ROM.read_bytes()
    off = int(sys.argv[1], 16)
    rec = codec.Record(rom, off)
    blob = rec.payload()
    print(f"record {off:#x} {rec.codec_name()} total {rec.total} sections {rec.count}")
    if "--raw" in sys.argv:
        for i in range(0, len(blob), 16):
            print(f"{i:5x}: {blob[i:i+16].hex(' ')}")
        return
    pos = 0
    line = []
    while pos + 2 <= len(blob):
        w = int.from_bytes(blob[pos:pos + 2], "little")
        if w == 3 and pos + 4 <= len(blob):
            n = int.from_bytes(blob[pos + 2:pos + 4], "little")
            raw = blob[pos + 4:pos + 4 + n]
            if 0 < n <= 600 and raw.endswith(b"\0"):
                try:
                    t = raw.rstrip(b"\0").decode("cp932")
                    if line:
                        print(" ".join(line)); line = []
                    print(f"{pos:5x}: TEXT len={n} {t!r}")
                    pos += 4 + n
                    continue
                except UnicodeDecodeError:
                    pass
        if not line:
            line.append(f"{pos:5x}:")
        line.append(f"{w:04x}")
        if len(line) > 16:
            print(" ".join(line)); line = []
        pos += 2
    if line:
        print(" ".join(line))


if __name__ == "__main__":
    main()
