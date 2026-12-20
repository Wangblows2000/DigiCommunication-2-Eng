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


def apply(rom: bytearray, orig: bytes, arena, marker: bool = False, strict: bool = False,
          extra: dict | None = None):
    ui = json.loads((ROOT / "text/ja/ui.json").read_text("utf-8"))
    # code strings and fixed-field tables the pointer scans miss (profile card, ranking):
    # same entry format, hand-made (docs/re/ui.md "ui_manual.json")
    man = ROOT / "ref/ui_manual.json"
    if man.exists():
        have = {u["offset"] for u in ui}
        ui += [u for u in json.loads(man.read_text("utf-8")) if u["offset"] not in have]
    en = load_en()
    en.update({k: v for k, v in (extra or {}).items() if k.startswith("ui:")})
    inplace = moved = kept = 0
    fails = []
    merged = 0
    for u in ui:
        if u.get("in_mcm") or u.get("part_of"):
            merged += 1  # owned by the script rebuild / by the entry that starts the run
            continue
        s = en.get(u["id"], "")
        if not s.strip() or s.strip() == "KEEP":
            kept += 1
            continue
        o = u["offset"]
        if "head" in u:
            # the pointer targets an earlier byte of the same string: relocate the whole run
            h = u["head"]
            whole = en.get(f"ui:{h:#x}")
            if whole is None:
                pre = bytes(orig[h:o])
                if any(b >= 0x80 for b in pre):
                    fails.append(f"{u['id']}: Japanese head {u['head_ja']!r} at {h:#x} needs a "
                                 f"whole-string line ui:{h:#x}")
                    continue
                whole = pre.decode("ascii") + s
            try:
                raw = fit.encode(fit.normalize(whole))
            except fit.FitError as e:
                fails.append(f"{u['id']}: {e}")
                continue
            if len(raw) <= o - h + u["limit"]:
                rom[h:o + u["limit"] + 1] = raw + bytes(o + u["limit"] + 1 - h - len(raw))
                inplace += 1
                continue
            at = arena.take(len(raw) + 1)
            if at + len(raw) + 1 > len(rom):
                rom.extend(bytes(at + len(raw) + 1 - len(rom)))
            rom[at:at + len(raw) + 1] = raw + b"\0"
            for p in u["head_pointers"]:
                p = int(p, 16)
                if struct.unpack_from("<I", rom, p)[0] != 0x08000000 + h:
                    fails.append(f"{u['id']}: pointer at {p:#x} changed")
                    continue
                struct.pack_into("<I", rom, p, 0x08000000 + at)
            moved += 1
            continue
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
           f"merged {merged}, problems {len(fails)}"]
    out += [f"  UI OVERFLOW {f}" for f in fails]
    if strict and fails:
        raise SystemExit("BUILD FAILED: UI string overflow")
    return out
