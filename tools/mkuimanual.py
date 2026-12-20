"""Writes ref/ui_manual.json: UI strings the pointer scans missed (code strings with an ASCII head,
fixed 20-byte ranking store-name fields, mission strings starting with ASCII digits). tools/ui.py
merges it with text/ja/ui.json; English in work/tl/out/uim*.tsv. docs/re/ui.md "ui_manual.json".
usage: python3 -X utf8 tools/mkuimanual.py"""
import glob, json, struct
d = open(glob.glob('rom/*.gba')[0], 'rb').read()
out = []


def ptrs_to(o):
    p = struct.pack('<I', 0x08000000 + o)
    r = []
    j = d.find(p)
    while j >= 0:
        if j % 4 == 0 and not (0x170000 <= j < 0xAA0000):
            if not (0xD00000 <= o < 0xD80000) or o - 0x80 <= j < o:
                r.append(hex(j))
        j = d.find(p, j + 1)
    return r


def ent(o, ptrs=None, limit=None, note=''):
    e = d.find(b'\0', o)
    n = e
    while d[n] == 0:
        n += 1
    if ptrs is None:
        ptrs = ptrs_to(o)
    out.append({'id': f'ui:{o:#x}', 'offset': o, 'ja': d[o:e].decode('cp932'), 'bytes': e - o,
                'limit': limit if limit is not None else min(n - o - 1, ((e + 4) & ~3) - o - 1), 'pointers': ptrs,
                'font': 'h6x12', 'note': note})


ent(0x95518, ['0x88a0'], note='profile card name row / list label (player name + 店長)')
ent(0x95588, ['0x9478'], note='profile card Total W/L')
ent(0x15d664, ['0x523d0'], note='Manager Ranking row: rank + store')
for base, cnt, note in ((0x1625e4, 20, 'Manager Ranking store name (fixed 20-byte field)'),
                        (0x162814, 10, 'ranking store name, second table (fixed 20-byte field)')):
    for i in range(cnt):
        ent(base + 28 * i, [], limit=19, note=note)
for o in (0x11abac, 0x11abc8, 0x11abe4, 0x11ac10):
    ent(o, note='card shop / deck list line (ASCII head missed by the sweep)')
ent(0x1430e8, note='multiplier')
ent(0x1453f0, ['0x39ad0'], note='card explanation window type label (turbo), 44 px column')
ent(0x145498, ['0x3c718'], note='card explanation window 2nd label row under the nuisance type')
ent(0x1454a0, ['0x3c71c'], note='card explanation window 2nd label row: turbo / manager cost')
for o in (0xab25d8, 0xab265c, 0xab270c, 0xab272c, 0xab274c, 0xab2764):
    ent(o, note='store name format (ASCII head missed by the sweep)')
MISSION = [0xd77c97, 0xd340d7, 0xd352d3, 0xd364d7, 0xd376e3, 0xd388d7, 0xd388e6, 0xd39b4f, 0xd3ae43,
           0xd3ae52, 0xd3ae64, 0xd3d3a9, 0xd3e5f9, 0xd3f84b, 0xd3f85a, 0xd40aad, 0xd41d13, 0xd41d22,
           0xd42f8d, 0xd441e1, 0xd45621, 0xd46847, 0xd46856, 0xd47a7d, 0xd48d55, 0xd4a039, 0xd4b269,
           0xd4c4cd, 0xd4d70d, 0xd4e947, 0xd4fbfb, 0xd5335b, 0xd5336a, 0xd545c9, 0xd545d5, 0xd545e4,
           0xd5586d, 0xd56add, 0xd57d17, 0xd57d26, 0xd58f05, 0xd5a167, 0xd5b44f, 0xd5b45e, 0xd5d981,
           0xd5ebc9, 0xd5fe87, 0xd5fe96, 0xd61ab9, 0xd63e9f, 0xd63eae, 0xd65575, 0xd6670d, 0xd678a5,
           0xd678b9, 0xd68a49, 0xd68a55, 0xd69bcd, 0xd6adad, 0xd6adb9, 0xd6bf4d, 0xd6bf59, 0xd6d0f9,
           0xd6e859, 0xd6e865, 0xd6fa17, 0xd7ba53]
for o in MISSION:
    ent(o, note='mission string with an ASCII-digit head (missed by ref and the sweep)')
json.dump(out, open('ref/ui_manual.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out))
for x in out[33:]:
    print(x['id'], x['ja'], x['limit'], x['pointers'])
