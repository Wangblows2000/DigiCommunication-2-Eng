"""Tile budget of tilemapped MBMs: slot tiles, tiles the original map uses, and whether the
JA / EN image fits; with --need, how many new tiles the EN edit needs vs. how many are free.
usage: tilebudget.py NAME..   (NAME = work/gfx/ja/mbm stem; EN read from gfx/en/mbm when present)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbm
import redraw


def need(img, px):
    """(new unique tiles needed, free slots) for an edited picture."""
    orig_px = mbm.to_indices(img)
    w, h, bpp = img['w'], img['h'], img['bpp']
    tw = w // 8
    nt = len(img['mcm']['data']) // (8 * bpp)
    used, changed = set(), []
    for k in range(tw * (h // 8)):
        ty, tx = divmod(k, tw)
        if all(px[ty * 8 + y][tx * 8:tx * 8 + 8] == orig_px[ty * 8 + y][tx * 8:tx * 8 + 8] for y in range(8)):
            used.add(img['tilemap'][k] & 0x3FF)
        else:
            changed.append(k)
    tiles = img['mcm']['data']
    ts = 8 * bpp
    have = set()
    for i in used:
        for xf in (0, 1):
            for yf in (0, 1):
                have.add(mbm._flip(tiles[i * ts:(i + 1) * ts], bpp, xf, yf))
    new = set()
    for k in changed:
        ty, tx = divmod(k, tw)
        tb = mbm.tile_bytes(px, tx * 8, ty * 8, bpp)
        if tb not in have and not any(mbm._flip(tb, bpp, a, b) in new for a in (0, 1) for b in (0, 1)):
            new.add(tb)
    return len(new), len([i for i in range(nt) if i not in used and i != 0])


def main():
    rom = open(mbm.ROM_JA, 'rb').read()
    for n in sys.argv[1:]:
        img = mbm.read_mbm(rom, int(n.split('_')[0], 16))
        out = [n, 'bpp%d' % img['bpp'], 'map' if img['tilemap'] else 'linear', 'slot %d' % img['ntiles']]
        if img['tilemap']:
            out.append('map uses %d' % len({e & 0x3FF for e in img['tilemap']}))
        p = os.path.join(redraw.EN, n + '.png')
        if os.path.exists(p) and img['tilemap']:
            nn, fr = need(img, mbm.png_indices(p))
            out.append('EN needs %d new, %d free -> %s' % (nn, fr, 'ok' if nn <= fr else 'OVER by %d' % (nn - fr)))
        print(' '.join(out))


if __name__ == '__main__':
    main()
