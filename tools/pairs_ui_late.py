"""Review pairs for late UI English (engine-written): uim*.tsv and ui.zzzzfix.tsv.
Japanese from text/ja/ui.json (+ ref/ui_manual.json). -> work/review/uilate.pairs.tsv"""
import json, glob, os

ja = {}
for e in json.load(open('text/ja/ui.json', encoding='utf-8')):
    ja[e['id']] = e.get('ja', '')
if os.path.exists('ref/ui_manual.json'):
    m = json.load(open('ref/ui_manual.json', encoding='utf-8'))
    for e in (m if isinstance(m, list) else m.values()):
        o = e.get('offset')
        if o is not None:
            ja.setdefault(f'ui:{o:#x}', e.get('text', e.get('ja', '')))
rows = []
for f in sorted(glob.glob('work/tl/out/uim*.tsv')) + ['work/tl/out/ui.zzzzfix.tsv']:
    for ln in open(f, encoding='utf-8').read().split('\n'):
        if '\t' in ln and not ln.startswith('#'):
            i, t = ln.split('\t', 1)
            rows.append(f"{i}\t{ja.get(i, '?').replace(chr(10), '\\n')}\t{t}")
os.makedirs('work/review', exist_ok=True)
open('work/review/uilate.pairs.tsv', 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
print(len(rows), sum(r.split('\t')[1] == '?' for r in rows), 'without japanese')
