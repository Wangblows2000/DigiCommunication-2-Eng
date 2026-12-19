"""Build work/tl/ui.ja.tsv (raw UI strings) and work/tl/rec.ja.tsv (recovered messages).
ui id = ui:<offset hex>; slot = bytes until the next string (soft limit: 1 byte per English char).
rec id = rec:NNN (Japanese key order of ref/recovered_messages_ko.json; Korean values ignored)."""
import json

ui = json.load(open('ref/ui_strings.json', encoding='utf-8'))
ui.sort(key=lambda x: x['offset'])
with open('work/tl/ui.ja.tsv', 'w', encoding='utf-8') as f:
    f.write('# id\tslot_bytes\tjapanese\n')
    for i, u in enumerate(ui):
        nxt = ui[i + 1]['offset'] if i + 1 < len(ui) else u['offset'] + 64
        jb = len(u['text'].encode('cp932', 'replace'))
        slot = min(nxt - u['offset'], jb + 8) - 1
        f.write(f"ui:{u['offset_hex']}\t{slot}\t{u['text'].replace(chr(10), '\\n')}\n")
rec = json.load(open('ref/recovered_messages_ko.json', encoding='utf-8'))
with open('work/tl/rec.ja.tsv', 'w', encoding='utf-8') as f:
    for i, k in enumerate(rec):
        f.write(f"rec:{i:03d}\t{k.replace(chr(10), '\\n')}\n")
json.dump(list(rec), open('text/ja/recovered.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(ui), 'ui', len(rec), 'rec')
