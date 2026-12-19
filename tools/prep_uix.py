"""work/tl/uix.ja.tsv: the 413 raw strings tools/sjisscan.py found (ref/ui_extra.json).
id = ui:<offset hex> (same id space as ui.ja.tsv; English goes to work/tl/out/uix.tsv, which
tlcheck.load_named('ui') and tools/ui.py pick up). All have pointers, so length is free."""
import json

d = json.load(open('ref/ui_extra.json', encoding='utf-8'))
d.sort(key=lambda x: x['offset'])
with open('work/tl/uix.ja.tsv', 'w', encoding='utf-8') as f:
    f.write('# id\tnote\tjapanese\n')
    for x in d:
        f.write(f"ui:{x['offset']:#x}\t-\t{x['text'].replace(chr(10), '\\n')}\n")
print(len(d))
