"""Stage-select stage tiles (raw OBJ 32x32, 4bpp, bank 10): frame i at 0xF6FCB0 + i*0x204
(u32 8 header just before each frame), 172 frames. Frames 4k-3..4k show stage k (three clear-state
variants, then the full tile); the lettering (rows 3..16) is the same in all four.
Writes gfx/specs/stagetiles.json for redraw.py: background of the name area rebuilt from row 17
(colfill), name redrawn, original digit / F kept right of `cut`. PKO n and EX n stay (English).
Long names (PIYOKO, DEJIKO) take the full width with the stage number on a second tiny line.
usage: stagetiles.py  (then: redraw.py gfx/specs/stagetiles.json)"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
BASE, STRIDE = 0xF6FCB0, 0x204

# stage k: (kind, outline idx, suffix for full-width layouts)
BGG = ('h6x12', ['BGG'])
SHOP = ('tiny', ['SHOP', 'ST.'])
BEACH = ('tiny', ['BEACH', 'HUT'])
STAGES = {}
for k in range(6, 11):
    STAGES[k] = (BGG, 2, None)
for k in range(11, 16):
    STAGES[k] = (SHOP, 1, None)
for k in range(16, 21):
    STAGES[k] = (BEACH, 2, None)
for k, n in zip(range(21, 24), '123'):
    STAGES[k] = ('PIYOKO', 2, n)
for k, n in zip(range(24, 29), '12345'):
    STAGES[k] = ('DEJIKO', 1, n)
STAGES[29] = (BEACH, 2, None)
STAGES[30] = ('PIYOKO', 2, 'F')
STAGES[31] = (BGG, 2, None)
STAGES[32] = ('DEJIKO', 1, 'F1')
STAGES[33] = ('DEJIKO', 1, 'F2')
for k in range(34, 39):
    STAGES[k] = (BGG, 2, None)


def name(i):
    return '%06X_32x32' % (BASE + i * STRIDE)


def ops_for(k, r3, r17):
    kind, oi, suf = STAGES[k]
    full = suf is not None
    cut = 30 if full else 23
    ops = [{'op': 'colfill', 'rect': [2, 3, cut - 1, 16], 'side': 'b'}]
    for x in range(20, min(cut, 28)):  # icon-frame edge in row 17 (full tiles): not background
        if r17[x] in (1, 2):
            ops.append({'op': 'fill', 'rect': [x, 3, x, 17], 'i': r17[x - 1]})
    ops += [{'op': 'fill', 'rect': [4, 3, min(cut - 1, 27), 3], 'i': 15},
            {'op': 'pixels', 'i': r3[28], 'pts': [[3, 3]]},
            {'op': 'pixels', 'i': r3[29], 'pts': [[2, 3]]}]
    if full:
        ops += [{'op': 'pixels', 'i': r3[3], 'pts': [[28, 3]]},
                {'op': 'pixels', 'i': r3[2], 'pts': [[29, 3]]}]
        ops.append({'op': 'text', 'font': 'tiny', 'lines': [kind, suf], 'lh': 6,
                    'rect': [2, 4, 29, 16], 'i': 15, 'o': oi, 'o8': True})
    else:
        font, lines = kind
        t = {'op': 'text', 'font': font, 'lines': lines, 'rect': [2, 4, cut - 1, 16],
             'i': 15, 'o': oi, 'o8': True}
        if len(lines) > 1:
            t['lh'] = 6
        ops.append(t)
    return ops


def main():
    from PIL import Image
    specs = []
    for k in sorted(STAGES):
        for i in range(4 * k - 3, 4 * k + 1):
            im = Image.open(os.path.join(ROOT, 'work', 'gfx', 'ja', 'obj', name(i) + '.png'))
            d = im.load()
            r3 = [d[x, 3] for x in range(32)]
            r17 = [d[x, 17] for x in range(32)]
            specs.append({'name': name(i), 'dir': 'obj', 'ops': ops_for(k, r3, r17)})
    out = os.path.join(ROOT, 'gfx', 'specs', 'stagetiles.json')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(s) for s in specs) + '\n]\n')
    print(len(specs), 'frames ->', out)


if __name__ == '__main__':
    main()
