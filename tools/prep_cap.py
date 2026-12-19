"""work/tl/cap.ja.tsv: 350 caption/lyric images (160x16 pre-rendered text). id = cap:NNN.
Japanese 'source' field only; the Korean 'translation' field is ignored."""
import json

c = json.load(open('ref/captions_index.json', encoding='utf-8'))
with open('work/tl/cap.ja.tsv', 'w', encoding='utf-8') as f:
    f.write('# id\toffset\tjapanese  (one 160x16 image each, max ~26 English chars)\n')
    for x in c:
        f.write(f"cap:{x['index']:03d}\t{x['offset_hex']}\t{x['source']}\n")
print(len(c))
