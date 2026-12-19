#!/usr/bin/env python3
"""Generate text/boxes.json: box context per record and per message id.

Evidence: the Japanese authors broke lines by hand at the box width (the engine wraps at a
fixed number of half-width cells: bubble = 16 cells, measured, docs/re/boxes.md). Per record,
the most common width of hand-broken lines (ignoring one hanging punctuation mark) gives the
record's box; card records (0xD12000-0xD18FFF) carry several boxes, so their messages are
classified one by one (name label = 12 cells; descriptions by their own breaks).
Measured contexts override this file's guesses through MEASURED below.

usage: python3 tools/mkboxes.py   (writes text/boxes.json)
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HANG = set("、。，．！？…」』）～ー")
SIZES = [12, 16, 18, 20, 24]
CONTEXTS = {
    "name12": {"width": 12, "lines": 2, "note": "card name label (goods/manager/job card)"},
    "bubble16": {"width": 16, "lines": 6, "note": "story speech bubble, measured 16 cells x 6 lines"},
    "card18": {"width": 18, "lines": 6, "note": "card effect text (job/manager cards)"},
    "talk20": {"width": 20, "lines": 6, "note": "mission talk / goods description"},
    "wide24": {"width": 24, "lines": 6, "note": "tutorial and minigame window"},
    "detail20": {"width": 20, "lines": 5, "hard": True, "max_bytes": 74,
                 "note": "character/card detail window (SELECT, A in the card phase): measured "
                         "20 digits = 120 px per line, 5 lines; a 6th draws past the frame, 7+ or "
                         "a 3-line name label corrupt the screen (docs/re/boxes.md)"},
}
BY_W = {12: "name12", 16: "bubble16", 18: "card18", 20: "talk20", 24: "wide24"}
# measured in the emulator (record -> context); wins over the guess
MEASURED = {
    "0xd303fc": "bubble16",
}


def cells(s):
    return sum(2 if ord(c) > 0xFF and not (0xFF61 <= ord(c) <= 0xFF9F) else 1 for c in s)


def broken_widths(ja):
    out = []
    for ln in ja.split("\n")[:-1]:
        w = cells(ln)
        if ln and ln[-1] in HANG and w > 2:
            w -= 2
        out.append(w)
    return out


def snap(w):
    for s in SIZES:
        if w <= s:
            return s
    return 24


def main():
    ja = json.loads((ROOT / "text/ja/messages.json").read_text("utf-8"))
    records, ids = {}, {}
    for r in ja:
        rec = r["record"]
        off = int(rec, 16)
        card = 0xD12000 <= off < 0xD19000
        c = Counter()
        for l in r["lines"]:
            for w in broken_widths(l["ja"]):
                c[snap(w)] += 1
        if rec in MEASURED:
            records[rec] = MEASURED[rec]
            continue
        if not card:
            big = [(n, w) for w, n in c.items() if w >= 16]
            records[rec] = BY_W[max(big)[1]] if big else "bubble16"
            continue
        # card records: per message
        records[rec] = "card18"
        for i, l in enumerate(r["lines"]):
            bw = broken_widths(l["ja"])
            j = l["ja"]
            if (cells(j.replace("\n", "")) <= 18 and "【" not in j and "[" not in j
                    and not any(p in j for p in "、。！？…～") and j.count("\n") <= 1):
                ids[l["id"]] = "name12"
            elif bw:
                ids[l["id"]] = BY_W[snap(max(bw))] if max(bw) > 12 else "card18"
                if ids[l["id"]] == "talk20":
                    ids[l["id"]] = "detail20"  # measured: 0xd14fbc:40/:120
    out = {"default": "bubble16", "contexts": CONTEXTS, "records": records, "ids": ids}
    (ROOT / "text/boxes.json").write_text(json.dumps(out, indent=1) + "\n", "utf-8")
    print(Counter(records.values()), Counter(ids.values()))


if __name__ == "__main__":
    main()
