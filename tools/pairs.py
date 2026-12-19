"""Review pairs: python3 tools/pairs.py NAME... -> work/review/NAME.pairs.tsv (id, ja, en).
Apply fixes: python3 tools/pairs.py --apply NAME -> rewrites work/tl/out/NAME.fix-applied.tsv overrides
(later file in name order wins in tlcheck/build merge)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import tlcheck


def esc(s):
    return s.replace('\n', '\\n')


def make(name):
    src = tlcheck.load_src(name)
    en, _ = tlcheck.load_en(name) if name.isdigit() else tlcheck.load_named(name)
    os.makedirs('work/review', exist_ok=True)
    with open(f'work/review/{name}.pairs.tsv', 'w', encoding='utf-8') as f:
        for r in src:
            if 'record' in r:
                f.write(f"# record {r['record']}\n")
            for l in r['lines']:
                f.write(f"{l['id']}\t{esc(l['ja'])}\t{esc(en.get(l['id'], ''))}\n")


def apply(name):
    fixes = []
    for ln in open(f'work/review/{name}.fix.tsv', encoding='utf-8').read().split('\n'):
        p = ln.split('\t')
        if len(p) >= 3 and not ln.startswith('#'):
            fixes.append((p[0], p[2]))
    pre = f'batch{name}' if name.isdigit() else name
    with open(f'work/tl/out/{pre}.zfix.tsv', 'w', encoding='utf-8') as f:
        for i, t in fixes:
            f.write(f'{i}\t{t}\n')
    print(len(fixes), 'fixes ->', f'work/tl/out/{pre}.zfix.tsv')


if __name__ == '__main__':
    if sys.argv[1] == '--apply':
        for n in sys.argv[2:]:
            apply(n)
    else:
        for n in sys.argv[1:]:
            make(n)
