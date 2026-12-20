#!/usr/bin/env python3
"""List the deck cards' explanation-window texts (deck edit, R on a card).

Card object +0x1C = record index i -> DSC [0x08AB1E4C + 8i + 4] (0x08039A00 -> 0x08056EC8). The
window shows script 0 of that record: TEXT 0 = name (title bar), TEXT 1.. = pages (tools/effpager.py).
Prints id, role, box context (text/boxes.json) and the Japanese.

  python3 -X utf8 tools/qa/cardtexts.py [--ids]   (--ids: only the page ids, one per line)
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import codec    # noqa: E402
import script   # noqa: E402

TABLE = 0xAB1E4C            # card record table: 8-byte entries, +4 = DSC (getter 0x08056EC8)
N = 200


def cards(rom):
    dsc = script.find_dsc(rom)
    by_dsc = {d: (mcm, offs) for mcm, (d, offs) in dsc.items()}
    for i in range(1, N):
        d = struct.unpack_from("<I", rom, TABLE + 8 * i + 4)[0] - 0x08000000
        if d < 0:
            continue                      # empty slot
        if d not in by_dsc:
            if d in dsc:   # pointer to the MCM itself
                by_dsc[d] = (d, dsc[d][1])
            else:
                break
        mcm, offs = by_dsc[d]
        blob = codec.Record(rom, mcm).payload()
        ins = script.parse(blob[offs[0]:offs[1]])
        texts = [(f"{mcm:#x}:{offs[0] + pos}", tx) for pos, op, args, tx in ins if op in script.TEXT_OPS]
        yield i, mcm, texts


def main():
    rom = next((ROOT / "rom").glob("*.gba")).read_bytes()
    boxes = json.loads((ROOT / "text/boxes.json").read_text("utf-8"))
    only_ids = "--ids" in sys.argv
    for i, mcm, texts in cards(rom):
        for k, (mid, tx) in enumerate(texts):
            if only_ids:
                if k:
                    print(mid)
                continue
            ctx = boxes["ids"].get(mid) or boxes["records"].get(mid.split(":")[0], boxes["default"])
            ja = tx.split(b"\0")[0].decode("cp932", "replace").replace("\n", "/")
            print(f"{i:2d} {mid:14s} {'name' if k == 0 else 'page'} {ctx:9s} {ja}")


if __name__ == "__main__":
    main()
