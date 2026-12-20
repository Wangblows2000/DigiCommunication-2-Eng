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
    # 10 more slots before 0xE6D04C (missed by the first survey; seen in the deck editor):
    # オール.. and the お手伝い helper cards (the card face shows only the character's name)
    0xE6BC24: ('M', ['ALL', 'PUPPET'], '2'),
    0xE6BE28: ('M', ['ALL', 'SLACKING'], '1'),
    0xE6C02C: ('M', ['ALL', 'TURBO'], '2'),
    0xE6C230: ('M', ['GEMA'], '2'),
    0xE6C434: ('M', ['AKARI', 'USADA'], '2'),
    0xE6C638: ('M', ["DEJIKO'S", 'MAMA'], '2'),
    0xE6C83C: ('M', ['MILFEULLE'], '2'),
    0xE6CA40: ('M', ['PIYOKO'], '2'),
    0xE6CC44: ('M', ['LOSE A', 'TURN'], '2'),  # 一回やすみ (no script string)
    0xE6CE48: ('M', ['CURSE'], '1'),
    0xE6D04C: ('M', ['EXODUS'], '1'),
    0xE6D250: ('M', ['RETURNS'], '2'),
    0xE6D454: ('M', ['EVENT'], '1'),
    0xE6D658: ('M', ['HAND', 'CHANGE'], '1'),
    0xE6D85C: ('M', ['FORGET-', 'FUL'], '1'),
    0xE6DA60: ('M', ['MILLION', 'YEN'], '2'),
    0xE6DC64: ('M', ['CUSTOMER', 'SWAP'], '1'),  # script: Customer Swap (26 px, KERN)
    0xE6DE68: ('M', ['BIG', 'SALE'], '1'),
    0xE6E06C: ('M', ['DUD'], '1'),
    0xE6E270: ('M', ['CURSE'], '1'),
    0xE6E474: ('M', ['INFINITE', 'COST'], '2'),
    0xE6E678: ('M', ['NON-', 'TURBO'], '0'),
    0xE6E87C: ('M', ['CARD', 'BAN'], '1'),  # 店長カード×(きんし) = Manager Card Ban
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


# per-line kerning (glyph index -> extra advance): CUSTOMER in tinyc is 28 px; T-O touch-free at -1,
# S-T at -1 joins the top bars (ST ligature) -> 26 px, inside the frame x 3..28
KERN = {0xE6DC64: [{2: -1, 3: -1}, None]}
# extra ink indices to erase in the name area (the ban card's red X: the English name says "BAN")
EXTRA_INK = {0xE6E87C: [4]}


def flat(off):
    """Commonest non-ink colour index in the JA card's name area (x 4..27, y 9..23)."""
    from collections import Counter
    from PIL import Image
    im = Image.open(os.path.join(ROOT, 'work', 'gfx', 'ja', 'obj', '%06X_32x32.png' % off))
    px = im.load()
    c = Counter(px[x, y] for x in range(4, 28) for y in range(9, 24) if px[x, y] not in (0, 5, 15))
    return c.most_common(1)[0][0]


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
        kern = KERN.get(off, [None] * len(name))
        w = max(len(redraw.render_line(n, font, kern=k)[0][0]) for n, k in zip(name, kern))
        # 26 px max inside the frame x 3..28; helper cards (off < 0xE6D04C) break the frame in JA
        # too (kana name over both borders), so MILFEULLE (27 px) may start one column left
        assert w <= 26 or (w == 27 and off < 0xE6D04C), (name, w)
        x0 = 2 if w == 27 else 3
        if off < 0xE6D04C:  # colourful art behind the kana: an inpaint smears it, use a flat fill
            ops += [{'op': 'fill', 'rect': [4, 9, 27, 23], 'i': flat(off)}]
        else:
            ops += [{'op': 'erase', 'rect': [4, 9, 27, 23],
                     'ink': [5, 15, 13] + EXTRA_INK.get(off, []), 'grow': 0}]
        ops += [
                {'op': 'text', 'lines': name, 'font': font, 'rect': [x0, 9, x0 + 25 + (w == 27), 23],
                 'i': 15, 'o': 5, 'lh': 7, 'kern': kern},
                {'op': 'copy', 'rect': [0, 9, x0 - 1, 23]}, {'op': 'copy', 'rect': [29, 9, 31, 23]}]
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
