#!/usr/bin/env python3
"""Show a script line with its neighbours (Japanese + English): python3 -X utf8 tools/ctx.py ID [N]"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import fit  # noqa: E402
import untl  # noqa: E402


def main():
    mid = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    rec, h = mid.split(":")
    t = untl.texts(untl.ROM.read_bytes(), int(rec, 16))
    en = fit.load_english()
    keys = sorted(t)
    i = keys.index(int(h))
    for k in keys[max(0, i - n):i + n + 1]:
        k2 = f"{rec}:{k}"
        mark = ">>" if k == int(h) else "  "
        print(mark, k2, repr(untl.show(t[k])), "||", repr(en.get(k2, "")))


if __name__ == "__main__":
    main()
