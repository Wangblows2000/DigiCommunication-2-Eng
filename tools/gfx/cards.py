"""Card OBJ labels (32x32 raw 4bpp, table 0xE6D04C stride 0x204, OBJ palette bank 15 =
work/gfx/pal/card.pal dumped on the shop board). Redraws banner (type), name and cost strip with
the 5-row caps font (tools/gfx/tiny.py) through redraw.py ops; writes gfx/en/obj/<OFF>_32x32.png
and work/gfx/sheets/cards_en.png (JA | EN, x4).
usage: cards.py
Index roles (bank 15): 5 navy ink, f white, 2 frame grey-violet, 9 lavender."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

ROOT = redraw.ROOT
BAN = {'M': 'MANAGER', 'T': 'TURBO', 'J': 'JOB', 'N': 'NUISANCE'}
# offset: (banner, name lines or None = keep, cost digit or None = keep bottom)
CARDS = {
    0xE6D04C: ('M', ['EXODUS'], '1'),
    0xE6D250: ('M', ['RETURNS'], '2'),
    0xE6D454: ('M', ['EVENT'], '1'),
    0xE6D658: ('M', ['HAND', 'CHANGE'], '1'),
    0xE6D85C: ('M', ['FORGET-', 'FUL'], '1'),
    0xE6DA60: ('M', ['MILLION', 'YEN'], '2'),
    0xE6DC64: ('M', ['CROWD', 'SWAP'], '1'),
    0xE6DE68: ('M', ['BIG', 'SALE'], '1'),
    0xE6E06C: ('M', ['DUD'], '1'),
    0xE6E270: ('M', ['CURSE'], '1'),
    0xE6E474: ('M', ['INFINITE', 'COST'], '2'),
    0xE6E678: ('M', ['NON-', 'TURBO'], '0'),
    0xE6E87C: ('M', ['MANAGER', 'CARD'], '1'),
    0xE6EA80: ('M', ['PUPPET'], '1'),
    0xE6EC84: ('M', ['PURIFY'], '2'),
    0xE6EE88: ('M', ['RETRY'], '1'),
    0xE6F08C: ('M', ['NO', 'COUNT'], '2'),
    0xE6F290: ('M', ['PLUNDER'], '2'),
    0xE6F494: ('M', ['SLOW', 'ROULETTE'], '1'),
    0xE6F698: ('M', ['SLACKING'], '0'),
    0xE6F89C: ('M', ['SIPHON'], '2'),
    0xE6FAA0: ('M', ['TV AD'], '2'),
    0xE6FCA4: ('M', ['ROWDY'], '1'),
    0xE700AC: ('T', None, '1'), 0xE702B0: ('T', None, '1'), 0xE704B4: ('T', None, '1'),
    0xE706B8: ('T', None, '1'), 0xE708BC: ('T', None, '1'), 0xE70AC0: ('T', None, '1'),
    0xE70CC4: ('T', None, '1'),
    0xE70EC8: ('J', ['TIDYING'], None),
    0xE714D4: ('J', ['TOUTING'], None),
    0xE71AE0: ('N', ['GUARD'], None),
    0xE71CE4: ('N', ['FAKE', 'TOUTING'], None),
    0xE71EE8: ('N', ['FAKE', 'MEMBERS'], None),
    0xE720EC: ('N', ['FAKE', 'SELLING'], None),
    0xE722F0: ('J', ['MEMBERS'], None),
    0xE728FC: ('J', ['MIMIC'], None),
    0xE72B00: ('J', ['SELLING'], None),
}


def banner(word):
    """Navy plate (rows 2..8) inside the card frame x 3..28 like the JA plate, white text; long
    words (NUISANCE / MANAGER, 26 px) use the condensed tinyc face and fill the frame width."""
    import tiny
    font = 'tiny' if tiny.width(word) <= 24 else 'tinyc'
    w = len(redraw.render_line(word, font)[0][0])
    assert w <= 26, (word, w)
    tx = 3 + (26 - w) // 2
    return [{'op': 'fill', 'rect': [max(3, tx - 2), 2, min(28, tx + w + 1), 8], 'i': 5},
            {'op': 'text', 'text': word, 'font': font, 'rect': [tx, 3, tx + w - 1, 7], 'i': 15}]


def spec(off, ban, name, cost):
    ops = banner(BAN[ban])  # banner plate rows 2..8 inside the frame
    if name:
        # ink incl. the navy outline stays inside the frame x 3..28 (deck grid: no bleed into the
        # next card); too wide in 'tiny' -> condensed 'tinyc' for the whole card, and a 25-26 px
        # line gets its outline clipped at the frame (copy the original columns back)
        import tiny
        font = 'tiny' if max(tiny.width(n) for n in name) <= 24 else 'tinyc'
        if font == 'tinyc':
            name = [n.replace('TT', 'Ŧ') for n in name]
        w = max(len(redraw.render_line(n, font)[0][0]) for n in name)
        assert w <= 26, (name, w)
        ops += [{'op': 'erase', 'rect': [4, 9, 27, 23], 'ink': [5, 15, 13], 'grow': 0},
                {'op': 'text', 'lines': name, 'font': font, 'rect': [3, 9, 28, 23], 'i': 15, 'o': 5,
                 'lh': 7},
                {'op': 'copy', 'rect': [0, 9, 2, 23]}, {'op': 'copy', 'rect': [29, 9, 31, 23]}]
    if cost is not None:
        big = off in (0xE6E270, 0xE6FAA0)  # wider frame, tall cost digit
        ops += [{'op': 'fill', 'rect': [3, 22, 28, 29] if big else [4, 24, 27, 28], 'i': 15},
                {'op': 'text', 'text': 'COST ' + cost, 'font': 'tiny', 'rect': [4, 24, 27, 28], 'i': 5}]
    return {'name': '%06X_32x32' % off, 'dir': 'obj', 'ops': ops}


NEXT = {'name': 'E6FEA8_32x32', 'dir': 'obj', 'ops': [  # すすむ button: text breaks the frame
    {'op': 'fill', 'rect': [0, 12, 31, 20], 'i': 0},
    {'op': 'text', 'text': 'NEXT', 'font': 'tiny', 'rect': [0, 12, 31, 20], 'i': 15, 'o': 5}]}


def main():
    names = []
    specs = [spec(off, *v) for off, v in sorted(CARDS.items())] + [NEXT]
    for s in specs:
        px, pal = redraw.apply(s)
        redraw.save(s['name'], px, pal, redraw.dirs(s)[1])
        names.append(s['name'])
    from PIL import Image
    z = 4
    S = Image.new('RGB', (8 * (64 * z + 12), ((len(names) + 7) // 8) * (32 * z + 6)), (255, 0, 255))
    for k, n in enumerate(names):
        a = Image.open(os.path.join(ROOT, 'work', 'gfx', 'ja', 'obj', n + '.png')).convert('RGB')
        b = Image.open(os.path.join(ROOT, 'gfx', 'en', 'obj', n + '.png')).convert('RGB')
        x, y = (k % 8) * (64 * z + 12), (k // 8) * (32 * z + 6)
        S.paste(a.resize((32 * z, 32 * z), Image.NEAREST), (x, y))
        S.paste(b.resize((32 * z, 32 * z), Image.NEAREST), (x + 32 * z + 2, y))
    S.save(os.path.join(ROOT, 'work', 'gfx', 'sheets', 'cards_en.png'))
    print('cards', len(names))


if __name__ == '__main__':
    main()
