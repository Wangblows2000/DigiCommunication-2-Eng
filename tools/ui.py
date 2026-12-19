#!/usr/bin/env python3
"""Raw UI strings (text/ja/ui.json, made by tools/ptrscan.py) -> ROM.

English: work/tl/out/ui*.tsv via tlcheck.load_named('ui'); 'KEEP' or empty = leave Japanese.
A string that fits its in-place limit is written in place (NUL padded). A longer one is
written to free space and every pointer listed for it is updated; one with no pointer
fails the build (shorten it, or find its reference).
"""
from __future__ import annotations

import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import fit  # noqa: E402


def load_en():
    import tlcheck
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        d, _ = tlcheck.load_named("ui")
    finally:
        os.chdir(cwd)
    return d


def apply(rom: bytearray, orig: bytes, arena, marker: bool = False, strict: bool = False):
    ui = json.loads((ROOT / "text/ja/ui.json").read_text("utf-8"))
    en = load_en()
    inplace = moved = kept = 0
    fails = []
    for u in ui:
        s = en.get(u["id"], "")
        if not s.strip() or s.strip() == "KEEP":
            kept += 1
            continue
        o = u["offset"]
        cur = bytes(rom[o:o + u["bytes"]])
        if cur != orig[o:o + u["bytes"]]:
            fails.append(f"{u['id']}: bytes changed by an earlier step")
            continue
        try:
            raw = fit.encode(fit.normalize(s))
        except fit.FitError as e:
            fails.append(f"{u['id']}: {e}")
            continue
        if len(raw) <= u["limit"]:
            rom[o:o + u["limit"] + 1] = raw + bytes(u["limit"] + 1 - len(raw))
            inplace += 1
        elif u["pointers"]:
            at = arena.take(len(raw) + 1)
            if at + len(raw) + 1 > len(rom):
                rom.extend(bytes(at + len(raw) + 1 - len(rom)))
            rom[at:at + len(raw) + 1] = raw + b"\0"
            for p in u["pointers"]:
                p = int(p, 16)
                if struct.unpack_from("<I", rom, p)[0] != 0x08000000 + o:
                    fails.append(f"{u['id']}: pointer at {p:#x} changed")
                    continue
                struct.pack_into("<I", rom, p, 0x08000000 + at)
            moved += 1
        else:
            fails.append(f"{u['id']}: {len(raw)} bytes > in-place limit {u['limit']} and no pointer "
                         f"({s!r})")
    out = [f"ui strings: in place {inplace}, relocated {moved}, kept Japanese {kept}, "
           f"problems {len(fails)}"]
    out += [f"  UI OVERFLOW {f}" for f in fails]
    if strict and fails:
        raise SystemExit("BUILD FAILED: UI string overflow")
    return out
