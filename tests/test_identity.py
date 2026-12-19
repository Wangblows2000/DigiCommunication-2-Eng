#!/usr/bin/env python3
"""Identity test: every MCM record decodes, re-encodes with tools/codec.py and decodes back
to the same payload; the re-encoded record fits the format (size header, codec pair).
Also reports how many sections re-encode byte-identical and size deltas.
Run: python3 tests/test_identity.py [--all]   (default: text records only, fast)"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import codec  # noqa: E402

ROM = ROOT / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"


def main() -> int:
    rom = ROM.read_bytes()
    text_recs = {int(r["record"], 16) for r in json.loads((ROOT / "text/ja/messages.json").read_text("utf-8"))}
    every = "--all" in sys.argv
    n = same = bad = grow = 0
    for rec in codec.iter_records(rom):
        if not every and rec.off not in text_recs:
            continue
        if rec.outer == codec.CODEC_NONE:
            continue
        for (data, used), p in zip(rec.sections(), rec.ptrs):
            n += 1
            enc = codec.encode_block(data, rec.outer, rec.inner, rec.huff_bits or 4)
            back = codec.decode_block(enc, 0, rec.outer, rec.inner)
            if back != data:
                bad += 1
                print(f"FAIL {rec.off:#x} section @{p:#x} {rec.codec_name()}")
                continue
            if enc[:used] == rom[p:p + used] and len(enc) <= ((used + 3) & ~3):
                same += 1
            if len(enc) > ((used + 3) & ~3):
                grow += 1
    print(f"sections {n}: roundtrip ok {n - bad}, byte-identical {same}, larger than original {grow}")
    return 1 if bad or n == 0 else 0


if __name__ == "__main__":
    sys.exit(main())
