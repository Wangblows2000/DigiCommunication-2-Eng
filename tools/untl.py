#!/usr/bin/env python3
"""List script TEXT ops by id with raw bytes (controls visible).

  python3 -X utf8 tools/untl.py [ID ...]        default: build/build_report.json 'untranslated'
  python3 -X utf8 tools/untl.py --tsv OUT       write id<TAB>ja (controls as {cN}/{/c}) for those ids

Controls are shown as {c1}..{c7} (colour start) and {/c} (0x1A colour end).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import codec  # noqa: E402
import script  # noqa: E402

ROM = ROOT / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"


def show(b: bytes) -> str:
    b = b.rstrip(b"\0")
    out, i = [], 0
    while i < len(b):
        c = b[i]
        if c == 0x0A:
            out.append("\n")
        elif 1 <= c <= 7:
            out.append(f"{{c{c}}}")
        elif c == 0x1A:
            out.append("{/c}")
        elif c < 0x20:
            out.append(f"{{x{c:02x}}}")
        elif (0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC) and i + 1 < len(b):
            pair = b[i:i + 2]
            out.append("♡" if pair == b"\x85\x40" else pair.decode("cp932", "replace"))
            i += 1
        else:
            out.append(bytes([c]).decode("cp932", "replace"))
        i += 1
    return "".join(out)


def texts(rom: bytes, mcm: int):
    """{header offset: raw TEXT bytes} for one script record."""
    dsc = script.find_dsc(rom)
    d_off, offs = dsc[mcm]
    blob = codec.Record(rom, mcm).payload()
    out = {}
    for a, b in zip(offs, offs[1:]):
        for pos, op, args, tx in script.parse(blob[a:b]):
            if op in script.TEXT_OPS:
                out[a + pos] = tx
    return out


def main():
    rom = ROM.read_bytes()
    args = sys.argv[1:]
    tsv = None
    if args[:1] == ["--tsv"]:
        tsv, args = args[1], args[2:]
    ids = args or json.loads((ROOT / "build/build_report.json").read_text("utf-8"))["untranslated"]
    cache = {}
    rows = []
    for mid in ids:
        rec, h = mid.split(":")
        rec = int(rec, 16)
        if rec not in cache:
            try:
                cache[rec] = texts(rom, rec)
            except Exception as e:  # noqa: BLE001
                cache[rec] = {}
                print(f"{rec:#x}: {e}", file=sys.stderr)
        tx = cache[rec].get(int(h))
        s = show(tx) if tx is not None else "<none>"
        rows.append((mid, s))
    if tsv:
        Path(tsv).write_text("".join(f"{k}\t{v.replace(chr(10), chr(92) + 'n')}\n" for k, v in rows), "utf-8")
    else:
        for k, v in rows:
            print(k, repr(v))


if __name__ == "__main__":
    main()
