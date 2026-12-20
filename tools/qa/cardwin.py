#!/usr/bin/env python3
"""Write a gbarun script that opens the card explanation window (deck edit, R) on N cards in a row
and shoots each page: append it to `progress.py deck --then`.

  python3 tools/qa/cardwin.py OUTDIR [--cards 10] [--pages 3] [--row-len 5] > then.txt
Cursor walk: RIGHT along the first row, DOWN, LEFT back along the next (the editor grid).
Shots: OUTDIR/c<k>_<page>.png (OUTDIR relative to the progress.py --out directory).
"""
import argparse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--cards", type=int, default=10)
    ap.add_argument("--pages", type=int, default=3)
    ap.add_argument("--row-len", type=int, default=5)
    ap.add_argument("--first", default="", help="moves before the first card, e.g. DOWN,DOWN")
    a = ap.parse_args()
    out = []
    for m in filter(None, a.first.split(",")):
        out.append(f"tap {m} 30")
    step = "RIGHT"
    for k in range(a.cards):
        out.append("tap R 60")
        for p in range(1, a.pages + 1):
            out.append(f"shot {a.outdir}/c{k}_{p}.png")
            if p < a.pages:
                out.append("tap RIGHT 40")
        out.append("tap B 60")
        if (k + 1) % a.row_len == 0:
            out.append("tap DOWN 30")
            step = "LEFT" if step == "RIGHT" else "RIGHT"
        else:
            out.append(f"tap {step} 30")
    print("\n".join(out))


if __name__ == "__main__":
    main()
