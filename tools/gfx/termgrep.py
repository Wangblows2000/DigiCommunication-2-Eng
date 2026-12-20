"""Glossary sweep helper: show script lines (work/review/all.final.tsv) whose Japanese contains a term.

usage: python3 -X utf8 tools/gfx/termgrep.py TERM [TERM ...] [-n MAX]
Prints: term, count, then up to MAX "JA => EN" pairs (short lines first)."""
import sys

ROWS = [l.rstrip('\n').split('\t') for l in open('work/review/all.final.tsv', encoding='utf-8')]


def main(a):
    n = 6
    if '-n' in a:
        i = a.index('-n'); n = int(a[i + 1]); del a[i:i + 2]
    for t in a:
        hits = [r for r in ROWS if len(r) >= 4 and t in r[2]]
        hits.sort(key=lambda r: len(r[2]))
        print(f'== {t}: {len(hits)}')
        for r in hits[:n]:
            print(f'   {r[1]}  {r[2][:40]}  =>  {r[3][:90]}')


if __name__ == '__main__':
    main(sys.argv[1:])
