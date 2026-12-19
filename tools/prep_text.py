"""Build text/ja/messages.json (Japanese source, stable ids) and translation batches.

Source: ref/messages.json from the Korean project (TAMTAMQ, MIT), Japanese `text` only.
id = <mcm_offset_hex>:<header>  (stable string identifier, used everywhere).
Batches: work/tl/batchNN.json, whole records kept together, ~N lines each.
"""
import json, os, sys

N_BATCH = int(sys.argv[1]) if len(sys.argv) > 1 else 10
src = json.load(open('ref/messages.json', encoding='utf-8'))
recs = []
for r in src:
    # 36 'blob_offset' lines are 2-char extractor noise in non-text records: skipped
    lines = [{'id': f"{r['mcm_offset_hex']}:{l['header']}", 'ja': l['text']} for l in r['lines'] if 'header' in l]
    if not lines:
        continue
    recs.append({'record': r['mcm_offset_hex'], 'reinsertable': r['reinsertable'],
                 'compression': r['compression'], 'nested_lz77': r['nested_lz77'], 'lines': lines})
os.makedirs('text/ja', exist_ok=True)
json.dump(recs, open('text/ja/messages.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

todo = [r for r in recs if r['reinsertable']]
total = sum(len(r['lines']) for r in todo)
per = total / N_BATCH
batches, cur, n = [], [], 0
for r in todo:
    cur.append(r)
    n += len(r['lines'])
    if n >= per * (len(batches) + 1) and len(batches) < N_BATCH - 1:
        batches.append(cur); cur = []
if cur:
    batches.append(cur)
os.makedirs('work/tl', exist_ok=True)
for i, b in enumerate(batches):
    out = [{'record': r['record'], 'lines': [{'id': l['id'], 'ja': l['ja'], 'en': ''} for l in r['lines']]} for r in b]
    json.dump(out, open(f'work/tl/batch{i:02d}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # readable view: '# record' lines, then id<TAB>japanese (\n escaped)
    with open(f'work/tl/batch{i:02d}.ja.tsv', 'w', encoding='utf-8') as f:
        for r in b:
            f.write(f"# record {r['record']}\n")
            for l in r['lines']:
                f.write(f"{l['id']}\t{l['ja'].replace(chr(10), '\\n')}\n")
    print(f'batch{i:02d}', len(b), 'records', sum(len(r['lines']) for r in b), 'lines',
          sum(len(l['ja']) for r in b for l in r['lines']), 'ja chars')
print('total lines', total)
