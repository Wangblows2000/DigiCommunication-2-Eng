#!/usr/bin/env python3
"""Sweep the ROM for raw (uncompressed) Shift-JIS strings that ref/ui_strings.json missed.

A candidate is a NUL-terminated run outside every MCM/DSC record (codec.iter_records stored
range) and outside the MFM font glyph tables, starting after a NUL (or at a 4-byte boundary),
that decodes as CP932 with at least one full-width Japanese character and only printable
characters (ASCII, half-width kana, full-width, \\n). Runs already covered by
ref/ui_strings.json are skipped.

Kept as real strings: candidates with an aligned 0x08xxxxxx pointer outside compressed data
(code literal pools, tables), or inside a run of pointered strings (the same table area).
Writes ref/ui_extra.json ({offset, offset_hex, text, pointers}); tools/ptrscan.py merges it.

  python3 -X utf8 tools/sjisscan.py [--all]   (--all also prints pointerless candidates)
"""
from __future__ import annotations

import argparse
import bisect
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import codec  # noqa: E402

ROM = ROOT / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"
END = 0xFC0000  # free space after this
# code (literal pools decode as stray kanji), graphics/sound data, the kinsoku table
JUNK = [(0, 0x94000), (0x170000, 0xAA0000), (0xF00000, END)]
# reviewed by eye: pointered data that decodes as stray kana/kanji
NOT_TEXT = {0x094601, 0x094639, 0x094841, 0x0E141A, 0x0F92AC}


def font_ranges(rom: bytes):
    out = []
    i = rom.find(b"MFM\0")
    while i >= 0:
        n, sz = struct.unpack_from("<HH", rom, i + 8)
        p = struct.unpack_from("<I", rom, i + 16)[0] - 0x08000000
        if 0 <= p < len(rom) and 0 < n < 10000 and 0 < sz < 512:
            out.append((min(i, p), max(i + 20, p + n * sz)))
        i = rom.find(b"MFM\0", i + 4)
    return out


def decode(b: bytes):
    try:
        s = b.decode("cp932")
    except UnicodeDecodeError:
        return None
    full = 0
    for ch in s:
        o = ord(ch)
        if ch == "\n" or 0x20 <= o < 0x7F or 0xFF61 <= o <= 0xFF9F:
            continue
        if o < 0x20 or 0x7F <= o < 0xA0:
            return None
        if 0x3040 <= o <= 0x30FF or 0x4E00 <= o <= 0x9FFF or 0xFF01 <= o <= 0xFF5E or \
                0x3000 <= o <= 0x303F or 0x2000 <= o <= 0x26FF:
            full += 1
        else:
            return None
    return s if full else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    rom = ROM.read_bytes()
    skip = sorted([(r.off, r.stored_end()) for r in codec.iter_records(rom)] + font_ranges(rom))
    starts = [s for s, _ in skip]

    def skipped(x):
        i = bisect.bisect_right(starts, x) - 1
        return i >= 0 and skip[i][0] <= x < skip[i][1]

    known = []
    for u in json.loads((ROOT / "ref/ui_strings.json").read_text("utf-8")):
        b = u["text"].encode("cp932", "replace")
        known.append((u["offset"], u["offset"] + len(b) + 1))
    known.sort()
    kstarts = [s for s, _ in known]

    def is_known(x):
        i = bisect.bisect_right(kstarts, x) - 1
        return i >= 0 and known[i][0] <= x < known[i][1]

    words = {}
    for i in range(0, END - 3, 4):
        v = struct.unpack_from("<I", rom, i)[0]
        if 0x08000000 <= v < 0x08000000 + END and not skipped(i):
            words.setdefault(v - 0x08000000, []).append(i)

    cands = []
    i = 0
    while i < END:
        if rom[i] < 0x81 or (i and rom[i - 1] != 0 and i % 4):
            i += 1
            continue
        j = rom.find(b"\0", i, i + 512)
        if j < 0:
            i += 1
            continue
        s = decode(rom[i:j])
        if s and not skipped(i) and not any(lo <= i < hi for lo, hi in JUNK):
            b = i  # the run may start with ASCII ("%d", digits): walk back to the NUL
            while b > 0 and 0x20 <= rom[b - 1] < 0x7F:
                b -= 1
            k = bisect.bisect_left(kstarts, b)
            ref_inside = k < len(kstarts) and kstarts[k] <= j  # ref split this run (a "head")
            if not (is_known(b) or is_known(i) or ref_inside or b in NOT_TEXT):
                st = i if words.get(i) and not words.get(b) else b
                cands.append((st, rom[st:j].decode("cp932"), [hex(p) for p in words.get(st, [])]))
            i = j + 1
            continue
        i += 1
    kept = [c for c in cands if c[2]]
    # pointerless strings between pointered ones in the same table area (gap < 64 bytes)
    near = set()
    for k, c in enumerate(cands):
        if c[2]:
            continue
        lo = cands[k - 1] if k else None
        hi = cands[k + 1] if k + 1 < len(cands) else None
        if (lo and lo[2] and c[0] - lo[0] < 64) or (hi and hi[2] and hi[0] - c[0] < 64):
            near.add(c[0])
    # pointerless runs near pointered ones were all fragments (mid-character starts, tails of a
    # pointered run): listed with --all only
    out = [{"offset": o, "offset_hex": hex(o), "text": s, "pointers": p}
           for o, s, p in cands if p]
    (ROOT / "ref/ui_extra.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                            "utf-8")
    for o, s, p in cands:
        if p or o in near or a.all:
            print(f"{o:#08x} {'P' if p else ('n' if o in near else '-')} {s!r}")
    print(f"{len(cands)} candidates, {len(kept)} with pointers, {len(near)} near them "
          f"-> ref/ui_extra.json ({len(out)})")


if __name__ == "__main__":
    main()
