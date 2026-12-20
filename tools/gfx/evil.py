"""CG 0xC9DC28: the big black kanji 悪 behind the three Black Gema Gema Gang members -> "EVIL".
The kanji (index 1, solid strokes) is found by a 3x3 opening (thin character outlines of the same
index survive), refilled with the backdrop: purple 15 outside the spotlight cone, 125 inside it
(cone edges fitted from the visible cone rows). "EVIL" is drawn behind the characters (only over
backdrop pixels). The picture wraps: rows 0..23 continue below row 159.
usage: evil.py  -> gfx/en/mbm/0c9dc28_240x160.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

NAME = '0c9dc28_240x160'
INK, BG, CONE = 1, 15, 125
TOP = 24  # picture row 0 = image row 24


def main():
    px, pal = redraw.load(NAME)
    H, W = len(px), len(px[0])

    def P(Y):  # picture row -> image row
        return (Y + TOP) % H

    ink = {(x, y) for y in range(H) for x in range(W) if px[y][x] == INK}
    core = {(x, y) for x, y in ink if all(((x + dx) % W, (y + dy) % H) in ink
                                          for dx in (-1, 0, 1) for dy in (-1, 0, 1))}
    blob = {((x + dx) % W, (y + dy) % H) for x, y in core for dx in (-1, 0, 1) for dy in (-1, 0, 1)} & ink

    def dark(x, y):
        c = pal[3 * px[y][x]:3 * px[y][x] + 3]
        return px[y][x] not in (BG, CONE) and sum(c) < 3 * 100
    for _ in range(2):  # kanji edge pixels (AA, outline) next to the strokes
        blob |= {((x + dx) % W, (y + dy) % H) for x, y in blob for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                 if dark((x + dx) % W, (y + dy) % H)}
    # cone edges: rows where cone pixels touch the backdrop on that side (not hidden by ink)
    L, R = [], []
    for Y in range(H):
        row = px[P(Y)]
        xs = [x for x in range(W) if row[x] == CONE]
        if not xs:
            continue
        if xs[0] > 2 and BG in row[xs[0] - 3:xs[0]] and INK not in row[xs[0] - 3:xs[0]]:
            L.append((Y, xs[0]))
        if xs[-1] < W - 3 and BG in row[xs[-1] + 1:xs[-1] + 4] and INK not in row[xs[-1] + 1:xs[-1] + 4]:
            R.append((Y, xs[-1]))

    def fit(pts):
        n = len(pts)
        my = sum(p[0] for p in pts) / n
        mx = sum(p[1] for p in pts) / n
        k = sum((p[0] - my) * (p[1] - mx) for p in pts) / max(1e-9, sum((p[0] - my) ** 2 for p in pts))
        return lambda Y: mx + k * (Y - my)

    def aa(x, y):  # kanji anti-aliasing: lime-ish or dark-purple mixes
        v = px[y][x]
        r, g, b = pal[3 * v:3 * v + 3]
        return v not in (BG, CONE) and ((g > r + 8 and g > b + 20) or v in (13, 18))
    for _ in range(2):
        blob |= {((x + dx) % W, (y + dy) % H) for x, y in blob for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                 if aa((x + dx) % W, (y + dy) % H)}
    import collections
    ring = collections.Counter(px[(y + dy) % H][(x + dx) % W] for x, y in blob for dx in (-1, 0, 1)
                               for dy in (-1, 0, 1) if ((x + dx) % W, (y + dy) % H) not in blob)
    if '-v' in sys.argv:
        print('ring', [(i, pal[3 * i:3 * i + 3], n) for i, n in ring.most_common(12)])
    fl, fr = fit(L), fit(R)
    for x, y in blob:
        Y = (y - TOP) % H
        px[y][x] = CONE if fl(Y) <= x <= fr(Y) else BG
    spec = {'name': NAME, 'ops': []}
    o = {'op': 'aafit', 'text': 'EVIL', 'font': 'Inter-Black.otf', 'rect': [40, TOP + 6, 200, TOP + 132],
         'sx': 0.5, 'color': INK, 'under': [BG, CONE], 'allow': [INK, BG, CONE, 18, 31, 2]}
    before = [r[:] for r in px]
    redraw.op_aafit(px, pal, o)
    new = {(x, y) for y in range(H) for x in range(W) if px[y][x] != before[y][x]}
    # kanji residue: specks (1-2 px) of non-backdrop colour left in the backdrop / cone that are
    # not part of the new letters -> majority backdrop neighbour (character outlines are lines:
    # fewer than 6 backdrop neighbours, kept)
    for _ in range(3):
        fix = []
        for y in range(H):
            for x in range(W):
                v = px[y][x]
                nb = [px[(y + dy) % H][(x + dx) % W] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                      if dx or dy]
                if v != INK and nb.count(INK) >= 6:  # backdrop / AA holes inside letters
                    fix.append((x, y, INK))
                    continue
                if v in (BG, CONE) or (x, y) in new:
                    continue
                bgn = [n for n in nb if n in (BG, CONE)]
                if len(bgn) >= 6:
                    fix.append((x, y, max(set(bgn), key=bgn.count)))
        for x, y, v in fix:
            px[y][x] = v
    redraw.save(NAME, px, pal)
    print('drew', NAME, 'kanji px', len(blob), 'cone fit', len(L), len(R))


if __name__ == '__main__':
    main()
