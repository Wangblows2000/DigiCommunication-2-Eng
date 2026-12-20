#!/usr/bin/env python3
"""Script record payload sizes, Japanese ROM vs a build (decompressed bytes per DSC record).

  python3 tools/qa/recsizes.py BUILD.gba [--top 20] [--rec 0xd277c8]

Lists the records whose English payload grew the most, and the largest payloads of each ROM:
the game decompresses a record into RAM, so a payload past the largest Japanese one is a suspect
for heap overruns (docs/re/engine.md).
"""
import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import codec  # noqa: E402
import script  # noqa: E402
from build import ROM_PATH  # noqa: E402


def sizes(rom: bytes, dsc: dict) -> dict:
    out = {}
    for mcm, (d_off, offs) in dsc.items():
        at = struct.unpack_from("<I", rom, d_off + 8)[0] - 0x08000000
        try:
            out[mcm] = (codec.Record(rom, at).payload().__len__(), at)
        except Exception:
            pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--rec")
    a = ap.parse_args()
    orig = ROM_PATH.read_bytes()
    new = Path(a.build).read_bytes()
    dsc = script.find_dsc(orig)
    ja, en = sizes(orig, dsc), sizes(new, dsc)
    rows = [(mcm, ja[mcm][0], en[mcm][0]) for mcm in ja if mcm in en]
    if a.rec:
        r = int(a.rec, 16)
        print(f"{r:#x}: ja {ja[r][0]} en {en[r][0]} (at {en[r][1]:#x})")
        return
    print("max ja payload", max(r[1] for r in rows), "max en payload", max(r[2] for r in rows))
    for mcm, j, e in sorted(rows, key=lambda r: -r[2])[:a.top]:
        print(f"{mcm:#x} ja {j:6d} en {e:6d} (+{e - j})")


if __name__ == "__main__":
    main()
