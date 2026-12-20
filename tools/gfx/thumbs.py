"""CG gallery 32x32 thumbnails of text cards (white card, faint X, heading + unreadable body lines).
Redraw: white card, X rebuilt, English heading in the tiny caps font, body lines as grey greeking
in the original line layout (the body is 1-2 px blur at this size, unreadable in Japanese too).
usage: thumbs.py  -> gfx/en/mbm/<name>.png for every entry in THUMBS"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

THUMBS = {  # name: heading (Japanese heading read from the thumbnail)
    '0ae1464_32x32': 'SYSTEM',    # システム
    '0ae21c4_32x32': 'SUBGAME',   # サブゲーム
    '0ae4f98_32x32': 'MISSION',   # ミッション
    '0ae5410_32x32': 'MISSION',
    '0ae55cc_32x32': 'MISSION',
}
CARD_H = 21  # rows 0..20 are the card; below is the transparent/cyan area


def nearest(pal, rgb):
    return min(range(len(pal) // 3), key=lambda i: sum((pal[i * 3 + k] - rgb[k]) ** 2 for k in range(3)))


def lum(pal, i):
    return sum(pal[i * 3:i * 3 + 3])


def build(name, head):
    px, pal = redraw.load(name)
    W = len(px[0])
    white, xcol = nearest(pal, (255, 255, 255)), nearest(pal, (0xd5, 0xde, 0xde))
    ink, grey, soft = nearest(pal, (0x7b, 0x7b, 0x7b)), nearest(pal, (0xac, 0xac, 0xa4)), nearest(pal, (0xcd, 0xd5, 0xd5))
    dark = lambda v: lum(pal, v) < 3 * 0xd0
    # body line bands below the heading (rows 8..18), from the original's dark pixels
    rows = [y for y in range(8, CARD_H - 1) if any(dark(px[y][x]) for x in range(2, W - 2))]
    bands, cur = [], []
    for y in rows:
        if cur and y != cur[-1] + 1:
            bands.append(cur)
            cur = []
        cur.append(y)
    if cur:
        bands.append(cur)
    bands = [b[k:k + 3] for b in bands for k in range(0, len(b), 3) if len(b[k:k + 3]) >= 2]  # ~3-row lines
    runs = []
    for b in bands:
        xs = sorted({x for y in b for x in range(2, W - 2) if dark(px[y][x])})
        seg = [[xs[0], xs[0]]]
        for x in xs[1:]:
            if x - seg[-1][1] <= 3:
                seg[-1][1] = x
            else:
                seg.append([x, x])
        runs.append((b[0] + len(b) // 2, seg))
    out = [r[:] for r in px]
    for y in range(CARD_H):
        for x in range(W):
            out[y][x] = white
    for y in range(1, CARD_H - 1):  # X corner to corner
        x = round(1 + (y - 1) * (W - 3) / (CARD_H - 3))
        out[y][x] = out[y][W - 1 - x] = xcol
    for yc, seg in runs:  # greeking: dotted grey bar, soft row under it
        for x0, x1 in seg:
            for x in range(x0, x1 + 1):
                out[yc][x] = grey if (x - x0) % 4 != 3 else soft
                if yc + 1 < CARD_H - 1:
                    out[yc + 1][x] = soft
    m, (t, b) = redraw.render_line(head, 'tiny')
    x0 = (W - len(m[0])) // 2
    for y in range(t, b + 1):
        for x, v in enumerate(m[y]):
            if v:
                out[2 + y - t][x0 + x] = ink
    redraw.save(name, out, pal)
    return name


def main():
    for n, h in THUMBS.items():
        print(build(n, h))


if __name__ == '__main__':
    main()
