"""Menu OBJ labels (128x32 = two 64x32 halves, raw 4bpp at 0xF8CB18.., stride 0x404 per half).
All labels share one oval (rim R, inner rim/dots D, fill F; index assignment differs per label).
Builds a clean oval in role space by voting over every label's non-text pixels, recolours it with
each label's own indices, and draws the English text (game font k12/k10, bold, outline + shadow
in the label's own text colours). Writes gfx/en/obj/<OFF>_64x32.png for both halves.
usage: menulabels.py [--sheet OUT.png]"""
import collections
import os
import sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
JA = os.path.join(ROOT, 'work', 'gfx', 'ja', 'obj')
EN = os.path.join(ROOT, 'gfx', 'en', 'obj')

LABELS = {  # left-half offset -> English (list = two lines); None = no Japanese, keep
    0xF8CB18: 'Album', 0xF8D320: 'New Game', 0xF8DB28: 'Cards & Shop', 0xF8E330: 'Collection',
    0xF8EB38: 'Play with Friends', 0xF8F340: 'Continue', 0xF8FB48: 'Debug',
    0xF90350: 'Build Battle Deck', 0xF90B58: 'Collection', 0xF91360: 'Play Games',
    0xF91B68: 'Profile Cards', 0xF92370: 'Card Trade', 0xF92B78: 'Card Trade',
    0xF93380: ['Trade with', 'DigiCommunication'], 0xF93B88: 'View Cards', 0xF94390: 'Memories',
    0xF94B98: 'Stage Select', 0xF953A0: None, 0xF95BA8: 'Manager Ranking', 0xF963B0: 'View Shop',
    0xF96BB8: 'Music', 0xF973C0: 'Minigames', 0xF97BC8: 'View Saved Data',
    0xF983D0: ['Not Even Good', 'to Eat, nyo'], 0xF98BD8: 'Trade Data', 0xF993E0: 'Fukuwarai',
    0xF99BE8: 'How to Play', 0xF9A3F0: 'How to Play', 0xF9ABF8: 'Party Games',
    0xF9B400: 'Petit Games', 0xF9BC08: 'Piyoko', 0xF9C410: ['Cherry Blossoms &', 'Caterpillars, nyu'],
    0xF9CC18: 'Ranking', 0xF9D420: 'Concentration', 0xF9DC28: 'Start Game',
    0xF9E430: 'Aerial Acrobatics!', 0xF9EC38: 'Battle', 0xF9F440: 'Start Battle',
}
REF = 0xF8CB18
REF_ROLES = {7: 'R', 14: 'D', 8: 'F'}
XMAX = 120  # widest text block incl. outline + shadow (x 4..123)


def load(off):
    a = Image.open(os.path.join(JA, '%06X_64x32.png' % off))
    b = Image.open(os.path.join(JA, '%06X_64x32.png' % (off + 0x404)))
    px = [[a.getpixel((x, y)) if x < 64 else b.getpixel((x - 64, y)) for x in range(128)] for y in range(32)]
    return px, a.getpalette()


ROLE_FIX = {  # text covers most of the oval: read by eye from index dumps
    0xF93380: {'R': 6, 'D': 13, 'F': 10}, 0xF92370: {'R': 7, 'D': 14, 'F': 8},
    0xF92B78: {'R': 7, 'D': 13, 'F': 8}, 0xF99BE8: {'R': 5, 'D': 11, 'F': 10},
    0xF9A3F0: {'R': 7, 'D': 13, 'F': 8},
    0xF95BA8: {'R': 5, 'D': 11, 'F': 10}}  # voting picked the text outline 2 as fill (dark pill)


def roles_of(px, ref, off=None):
    if off in ROLE_FIX:
        return ROLE_FIX[off]
    m = {}
    for v, r in REF_ROLES.items():
        # oval ends only: the text rarely reaches them
        c = collections.Counter(px[y][x] for y in range(32) for x in list(range(20)) + list(range(108, 128))
                                if ref[y][x] == v)
        m[r] = c.most_common(1)[0][0]
    if len(set(m.values())) < 3:  # text covers the oval: same scheme as the reference
        m = {r: v for v, r in REF_ROLES.items()}
    return m


def template(all_px, ref):
    votes = [[collections.Counter() for _ in range(128)] for _ in range(32)]
    for off, px in all_px:
        m = roles_of(px, ref, off)
        inv = {v: r for r, v in m.items()}
        inv[0] = '0'
        for y in range(32):
            for x in range(128):
                r = inv.get(px[y][x])
                if r:
                    votes[y][x][r] += 1
    return [[(votes[y][x].most_common(1)[0][0] if votes[y][x] else 'F') for x in range(128)] for y in range(32)]


def text_colours(px, m):
    oval = set(m.values()) | {0}
    c = collections.Counter(v for r in px for v in r if v not in oval)
    dark = [v for v, _ in c.most_common() if 1 <= v <= 6]
    light = [v for v, _ in c.most_common() if v >= 8]
    if not dark or not light:
        raise SystemExit('text colours? roles %s, rest %s' % (m, c.most_common()))
    return light[0], dark[0]


def fit(text):
    lines = text if isinstance(text, list) else [text]
    # ('k10', 1, +2): one more px each side (x 3..124) beats sp 0, which glues i/l/l into a block
    # ("Caterpillars" read "Caterp?ars")
    for font, sp, extra in (('k12', 1, 0), ('k12', 0, 0), ('k10', 1, 0), ('k10', 1, 2), ('k10', 0, 0),
                            ('h5x10', 1, 0)):
        if len(lines) > 1 and font == 'k12':
            continue
        w = max(len(redraw.render_line(t, font, sp, 1)[0][0]) for t in lines) + 3
        if w <= XMAX + extra:
            return lines, font, sp, extra
    raise SystemExit('does not fit: %r' % text)


def draw(off, text, tpl, px):
    m = roles_of(px, REF_PX, off)
    fill, outline = text_colours(px, m)
    out = [[0 if tpl[y][x] == '0' else m[tpl[y][x]] for x in range(128)] for y in range(32)]
    lines, font, sp, extra = fit(text)
    e = extra // 2
    o = {'lines': lines, 'font': font, 'sp': sp, 'bold': 1, 'rect': [4 - e, 2, 123 + e, 29], 'i': fill, 'o': outline,
         's': outline, 'sdx': 1, 'sdy': 1, 'dy': 0}
    if len(lines) > 1:
        o['lh'] = 13
    redraw.op_text(out, o)
    return out


REF_PX = None


def main():
    global REF_PX
    offs = sorted(LABELS)
    pxs = {o: load(o) for o in offs}
    REF_PX = pxs[REF][0]
    tpl = template([(o, p) for o, (p, _) in pxs.items()], REF_PX)
    os.makedirs(EN, exist_ok=True)
    done = []
    for o in offs:
        if LABELS[o] is None:
            continue
        px, pal = pxs[o]
        out = draw(o, LABELS[o], tpl, px)
        for h, base in ((0, o), (64, o + 0x404)):
            im = Image.new('P', (64, 32))
            im.putdata([out[y][x + h] for y in range(32) for x in range(64)])
            im.putpalette(pal)
            im.save(os.path.join(EN, '%06X_64x32.png' % base))
        done.append(o)
    print('menu labels', len(done))
    if '--sheet' in sys.argv:
        import subprocess
        subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools', 'gfx', 'objsheet.py'),
                               sys.argv[sys.argv.index('--sheet') + 1], '2'] +
                              ['%06X,%06X' % (o, o + 0x404) for o in done])


if __name__ == '__main__':
    main()
