"""Dump merged English for every set: work/review/all.final.tsv (set, id, ja, en).
--apply FILE: route fixes (id<TAB>sev<TAB>english<TAB>reason) to work/tl/out/<set>.zzfix.tsv."""
import os, sys, glob
sys.path.insert(0, os.path.dirname(__file__))
import tlcheck

SETS = [os.path.basename(f)[5:7] for f in sorted(glob.glob('work/tl/batch??.json'))] + ['ui', 'rec', 'cap', 'engine']


def merged():
    for s in SETS:
        src = tlcheck.load_src(s)
        en, _ = tlcheck.load_en(s) if s.isdigit() else tlcheck.load_named(s)
        for r in src:
            for l in r['lines']:
                yield s, l['id'], l['ja'], en.get(l['id'], '')


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--apply':
        where = {i: s for s, i, _, _ in merged()}
        out = {}
        for ln in open(sys.argv[2], encoding='utf-8').read().split('\n'):
            p = ln.split('\t')
            if len(p) >= 3 and p[0] in where:
                out.setdefault(where[p[0]], []).append((p[0], p[2]))
        for s, fx in out.items():
            pre = f'batch{s}' if s.isdigit() else s
            with open(f'work/tl/out/{pre}.zzfix.tsv', 'a', encoding='utf-8') as f:
                for i, t in fx:
                    f.write(f'{i}\t{t}\n')
            print(s, len(fx))
    else:
        os.makedirs('work/review', exist_ok=True)
        with open('work/review/all.final.tsv', 'w', encoding='utf-8') as f:
            for s, i, ja, en in merged():
                f.write(f"{s}\t{i}\t{ja.replace(chr(10), '\\n')}\t{en.replace(chr(10), '\\n')}\n")
