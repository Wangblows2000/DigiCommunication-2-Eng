#!/usr/bin/env python3
"""Pointer scan for raw UI strings -> text/ja/ui.json.

For each ref/ui_strings.json entry: slot = bytes from the string start up to the next
non-zero byte after its terminator (the bytes the string may grow into in place), and every
4-byte-aligned ROM word equal to 0x08000000+offset that is not inside a compressed MCM
section (code literal pools and data tables). Strings with no pointer are referenced by
pointer arithmetic or from a table of a different shape: they can only be replaced in place.

usage: python3 tools/ptrscan.py      (writes text/ja/ui.json, prints a summary)
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import codec  # noqa: E402

ROM = ROOT / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"


def main():
    rom = ROM.read_bytes()
    ui = json.loads((ROOT / "ref/ui_strings.json").read_text("utf-8"))
    extra = ROOT / "ref/ui_extra.json"  # strings ref missed (tools/sjisscan.py)
    if extra.exists():
        ui += [{"offset": e["offset"], "text": e["text"], "extra": True}
               for e in json.loads(extra.read_text("utf-8"))]
    # compressed ranges (pointers found there are coincidences)
    comp = []
    for r in codec.iter_records(rom):
        # real stored end: a +0x1000 bound swallowed the mission pointer tables that follow
        # small MCMs (0xD340AC etc.), hiding 30+ UI pointers
        comp.append((r.off, r.stored_end()))
    comp.sort()

    def in_comp(x):
        import bisect
        i = bisect.bisect_right(comp, (x, 1 << 30)) - 1
        return i >= 0 and comp[i][0] <= x < comp[i][1]

    words = {}
    for i in range(0, len(rom) - 3, 4):
        v = struct.unpack_from("<I", rom, i)[0]
        if 0x08000000 <= v < 0x09000000:
            words.setdefault(v - 0x08000000, []).append(i)
    out = []
    n_ptr = 0
    seen = set()
    starts = {u["offset"] for u in ui}
    recs = sorted((r.off, r.stored_end()) for r in codec.iter_records(rom))

    def in_rec(x):
        import bisect
        i = bisect.bisect_right(recs, (x, 1 << 30)) - 1
        return i >= 0 and recs[i][0] <= x < recs[i][1]

    for u in sorted(ui, key=lambda x: (x["offset"], -len(x["text"]))):
        o = u["offset"]
        if o in seen:  # ref lists some strings twice (with and without leading spaces)
            continue
        seen.add(o)
        jb = u["text"].encode("cp932", "replace")
        end = o + len(jb)
        while rom[end] != 0:  # the stored bytes may differ from the decoded text
            end += 1
        nz = end
        while nz < len(rom) and rom[nz] == 0:
            nz += 1
        ptrs = [p for p in words.get(o, []) if not in_comp(p)]
        n_ptr += bool(ptrs)
        # in place: up to the next non-zero byte, but never past the 4-byte-aligned end of the
        # string's own slot (zero runs after it may be fields of the next structure)
        limit = min(nz - o - 1, ((end - o + 1 + 3) & ~3) - 1)
        e = {"id": f"ui:{o:#x}", "offset": o, "ja": u["text"], "bytes": end - o,
             "limit": limit, "pointers": [hex(p) for p in ptrs], "font": "unknown"}
        if in_rec(o):
            e["in_mcm"] = True  # script text inside a DSC record: the script rebuild owns it
        elif not ptrs:
            # the referenced string starts earlier in the same NUL-terminated run
            # (a digit / %d / Japanese prefix the ref list split off)
            s = o
            while rom[s - 1] != 0:
                s -= 1
            for t in range(s, o):
                tp = [p for p in words.get(t, []) if not in_comp(p)]
                if not tp:
                    continue
                if t in starts:
                    e["part_of"] = f"ui:{t:#x}"  # tail of another entry; that entry owns the run
                else:
                    e["head"] = t
                    e["head_ja"] = rom[t:o].decode("cp932", "replace")
                    e["head_pointers"] = [hex(p) for p in tp]
                break
        out.append(e)
    (ROOT / "text/ja/ui.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(out)} strings, {n_ptr} with pointers -> text/ja/ui.json")


if __name__ == "__main__":
    main()
