"""Title logo 0xB36C60 (240x160 8bpp tilemapped) in English, smooth like the original:
- the tilted colour squares behind the title are kept; the kana and their outlines are erased and
  the squares rebuilt under them (harmonic inpaint from the squares' own pixels);
- "DigiCommunication" in Fredoka Bold, drawn at 8x per glyph like the kana (left-to-right
  magenta -> orange -> yellow fill, white inner ring, grey outer ring, grey drop shadow, bounce and
  tilt), scaled down bilinearly and quantized to the logo palette;
- ribbon 打倒！ブラックゲマゲマ団 -> "Defeat! Black Gema Gema Gang" (Defeat! on a small tab, the gang
  on the ribbon), にょ badge -> "nyo".
Footprint stays inside the original's non-empty tiles (tile budget: tools/gfx/tilebudget.py).
usage: logo.py [--sheet OUT.png]   writes gfx/en/mbm/0b36c60_240x160.png"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smooth as sm

NAME = '0b36c60_240x160'
S = 8
Y = {41, 47, 48, 50, 55, 56, 53, 59, 61, 35, 42}
G = {36, 39, 43, 46, 51, 27, 34}
C = {17, 25, 29, 19}
# left edge of the big "2" for rows >= 115 (row, x)
TWO = [(115, 189), (120, 182), (125, 176), (128, 168), (129, 165), (130, 159), (131, 156)]


def in_two(x, y):
    if y < 94:
        return x >= 170
    if y <= 101:
        return x >= 170 + (y - 94) * 18 / 7
    if y < 115:
        return x >= 188
    return x >= float(np.interp(y, [p[0] for p in TWO], [p[1] for p in TWO]))


def background(idx, pal):
    h, w = idx.shape
    rgb = pal[idx]
    band = np.zeros((h, w), bool)
    for y in range(82, 130):
        for x in range(14, 191):
            band[y, x] = idx[y, x] != 0 and not in_two(x, y)
    nz = idx != 0
    edge = np.zeros_like(band)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        edge |= ~np.roll(np.roll(nz, dy, 0), dx, 1)
    known = np.zeros_like(band)
    for y in range(h):
        for x in range(w):
            if band[y, x]:
                i = idx[y, x]
                bg = (i in Y or i in G) if x < 128 else (i in G or i in C) if x < 160 else i in C
                known[y, x] = bg or (edge[y, x] and i not in RING_I)
    # olive / grey indices are the kana's rings and shadow, not the squares: never seed from them;
    # nearest-colour fill keeps the squares flat (harmonic inpaint blended them into olive mud)
    known &= ~np.isin(idx, MUD)
    fill = band & ~known
    out = sm.nearest_fill(rgb, known, fill)
    return out, band, fill


MUD = [27, 36, 15, 22, 30, 11, 7, 2, 23]
RING_I = {33, 38, 44, 54, 60, 57, 62, 63, 58}  # the kana's white / light-grey rings


def ribbon_clear(idx, pal, rgb):
    """Erase the white kana on the ribbon (x 62..156, y 131..141): light pixels -> ribbon pink."""
    lum = pal[idx].mean(-1)
    reg = np.zeros(idx.shape, bool)
    reg[131:142, 67:157] = True
    for y in range(131, 142):
        for x in range(67, 157):
            if in_two(x, y) or idx[y, x] == 0:
                reg[y, x] = False
    base = reg & (lum < 150) & (pal[idx][..., 0] > 180)
    fill = reg & ~base
    return sm.inpaint(rgb, base, fill, 300), fill


def nyo_clear(idx, pal, rgb):
    """Badge にょ (orange-red strokes on a yellow oval, x 193..213, y 124..137) -> plain yellow."""
    reg = np.zeros(idx.shape, bool)
    reg[125:137, 194:213] = True
    c = pal[idx]
    yellow = (c[..., 0] > 230) & (c[..., 1] > 180) & (c[..., 2] < 140)
    known = reg & yellow
    fill = reg & ~yellow & (idx != 0)
    # keep the oval's outer rim
    return sm.inpaint(rgb, known, fill, 300), fill


FILL = [(0.0, (232, 0, 128)), (0.22, (238, 30, 110)), (0.42, (246, 92, 84)), (0.62, (246, 128, 40)),
        (0.82, (250, 172, 30)), (1.0, (255, 214, 0))]
WHITE = (246, 246, 238)
RING = (106, 98, 100)
SHADOW = (74, 65, 82)


WAVE = [0.0, -0.6, 0.4, -0.2, -0.8, 0.5, -0.3, 0.6, -0.4, 0.5, -0.5, 0.3, -0.4, 0.5, -0.3, 0.4, 0.0]
TILT = [4, -3, 3, -4, 3, -3, 4, -2, 3, -4, 2, -3, 4, -3, 3, -2, 3]


def title_layers(t):
    c = sm.lerp(FILL, t)
    top = tuple(min(255, v + (255 - v) * 0.22) for v in c)

    def grad(u):
        u = min(max(u, 0), 1)
        return tuple(int(top[j] + (c[j] - top[j]) * min(1, u * 2.5)) for j in range(3))
    return [(int(2.2 * S), SHADOW, (int(1.0 * S), int(1.1 * S))),
            (int(2.2 * S), RING, (0, 0)),
            (int(1.15 * S), WHITE, (0, 0)),
            (0, grad, (0, 0))]


def title_layer(W, H):
    return word(W, H, *TITLE_FIT, **TITLE_KW)


# x0, x1, baseline (1x), layers; word() kwargs below
TITLE_FIT = (27.0, 170.0, 118.5, title_layers)
TITLE_KW = dict(k_big=1.45, SX=0.74, track=-0.03, slope=0.0)


def word(W, H, x0, x1, base, layers_at, text='DigiCommunication', big=(0, 4), k_big=1.7, track=-0.06,
         SX=0.86, fb='Fredoka-Bold.woff', wave=WAVE, tilt=TILT, slope=0.0):
    """Bouncing per-glyph title word fitted to x0..x1 (1x), baseline base; layers_at(t) -> glyph
    layers for the glyph at relative position t (0..1). Returns (hi-res canvas, em size at 1x)."""
    def adv(L):
        tot = 0
        for i, ch in enumerate(text):
            f = sm.font(fb, L * S * (k_big if i in big else 1))
            tot += f.getlength(ch) * SX + track * L * S
        return tot / S

    lo, hi = 5.0, 40.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if adv(mid) + 3 > x1 - x0:
            hi = mid
        else:
            lo = mid
    L = lo
    canvas = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    x = x0 * S
    glyphs = []
    for i, ch in enumerate(text):
        f = sm.font(fb, L * S * (k_big if i in big else 1))
        img, ox, oy = sm.glyph(ch, f, layers_at((x / S - x0) / (x1 - x0)), S, tilt[i], SX)
        gy = (base + wave[i] + slope * (x / S - x0)) * S
        glyphs.append((img, int(x - ox), int(gy - oy)))
        x += f.getlength(ch) * SX + track * L * S
    for img, px, py in glyphs:
        canvas.alpha_composite(img, (max(px, 0), max(py, 0)))
    return canvas, L


def text_layer(W, H, text, fnt, size, pos, layers, anchor='ls', angle=0.0, sx=1.0):
    """One line of smooth text at hi-res: pos (x, y) at 1x, layers like sm.glyph."""
    canvas = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    f = sm.font(fnt, size * S)
    img, ox, oy = sm.glyph(text, f, layers, S, angle)
    if sx != 1.0:
        img = img.resize((int(img.width * sx), img.height), Image.LANCZOS)
        ox = int(ox * sx)
    if anchor == 'ms':
        l, t, r, b = f.getbbox(text, anchor='ls')
        pos = (pos[0] - (r - l) * sx / 2 / S, pos[1])
    canvas.alpha_composite(img, (int(pos[0] * S - ox), int(pos[1] * S - oy)))
    return canvas


RIBF = {
    'B': ["##.", "#.#", "##.", "#.#", "#.#", "##."],
    'L': ["#..", "#..", "#..", "#..", "#..", "###"],
    'A': [".#.", "#.#", "#.#", "###", "#.#", "#.#"],
    'C': [".##", "#..", "#..", "#..", "#..", ".##"],
    'K': ["#.#", "#.#", "##.", "##.", "#.#", "#.#"],
    'G': [".##", "#..", "#..", "#.#", "#.#", ".##"],
    'E': ["###", "#..", "##.", "#..", "#..", "###"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#"],
    'N': ["#..#", "##.#", "#.##", "#..#", "#..#", "#..#"],
}
RIBF.update({
    'D': ["##.", "#.#", "#.#", "#.#", "#.#", "##."],
    'F': ["###", "#..", "##.", "#..", "#..", "#.."],
    'T': ["###", ".#.", ".#.", ".#.", ".#.", ".#."],
    '!': ["#", "#", "#", "#", ".", "#"],
})
TAB = (66, 123, 31, 133)  # x0, y0 (top border), width, y1 (exclusive; runs into the ribbon)
BORDER_I, FILL_I = 1, 6


def tab_plate(out, x0, y0, w, y1):
    for y in range(y0, y1):
        for x in range(x0, x0 + w):
            edge_x = x in (x0, x0 + w - 1)
            if y == y0 and edge_x:
                continue  # rounded corner
            if y == y0 or edge_x or (y == y0 + 1 and x in (x0 + 1, x0 + w - 2)):
                out[y, x] = BORDER_I if (y == y0 or edge_x) else FILL_I
            else:
                out[y, x] = FILL_I


NYO = [["##+", "#.#", "#.#", "#.#", "#.#"],
       ["#..#", "#..#", "#..#", "+###", "...#", "###+"],
       ["+##+", "#..#", "#..#", "#..#", "+##+"]]
NYO_X, NYO_Y = 197, 128

RIB_X = 70
# top row of the 6-row text per x (ribbon interior is lower at both ends)
RIB_Y = [(0, 134), (78, 133), (138, 134), (148, 135)]
WHITE_I, AA_I = 63, 40  # white, pale pink (AA on the pink ribbon)


def ribbon_text(out, text, x0, ys):
    x = x0
    for ch in text:
        if ch == ' ':
            x += 3
            continue
        g = RIBF[ch]
        y0 = max(y for xx, y in ys if xx <= x)
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '#':
                    out[y0 + r, x + c] = WHITE_I
        # soften the round letters' corners
        if ch in 'BCG':
            for r, c in ((0, 0), (5, 0)) if ch in 'CG' else ((0, 2), (5, 2)):
                if g[r][c] == '.':
                    out[y0 + r, x + c] = AA_I
        x += len(g[0]) + 1
    return x


def build():
    idx, pal = sm.load(NAME)
    H, W = idx.shape
    allow = set(range(1, 64))
    rgb, band, fill = background(idx, pal)
    rgb, rfill = ribbon_clear(idx, pal, rgb)
    rgb, nfill = nyo_clear(idx, pal, rgb)
    out = idx.copy()
    for m in (fill, rfill, nfill):
        q = sm.quantize(rgb, pal, allow)
        out[m] = q[m]
    tiles = sm.tile_mask(idx)
    # title lettering
    canvas, L = title_layer(W, H)
    lr, la = sm.downscale(canvas, W, H)
    region = tiles.copy()
    for y in range(H):
        for x in range(W):
            if in_two(x, y) and y < 131:
                region[y, x] = False
    out = sm.compose(out, pal, pal[out], lr, la, allow, region)
    # subtitle on the ribbon
    # white kana on the ribbon have no outline: crisp 1-px white caps (AA corners), 6 rows,
    # following the ribbon's curve (interior rows 132..139 mid, lower at both ends)
    ribbon_text(out, 'BLACK GEMA GEMA GANG', RIB_X, RIB_Y)
    # "Defeat!" tab over the squares, just above the ribbon start
    # (a pink tab growing out of the ribbon's top edge, same pixel caps as the ribbon)
    tab_plate(out, *TAB)
    ribbon_text(out, 'DEFEAT!', TAB[0] + 3, [(0, TAB[1] + 2)])
    # nyo
    # nyo: crisp 1-px strokes in the badge's red-orange (idx 18) with AA (35) like the kana
    x = NYO_X
    for g in NYO:
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v != '.':
                    out[NYO_Y + r, x + c] = 18 if v == '#' else 35
        x += len(g[0]) + 1
    sm.save(NAME, out, pal)
    return L


SMALL = '009cde4_240x56'
SM_TEXT = {5, 7, 8, 9, 10, 11, 12, 13, 14}


def small_layers(t):
    # soft blue glow behind the letters like the kana's (palette 2/3/4)
    return [(int(4.2 * S), (156, 180, 180), (0, 0)),
            (int(3.0 * S), (139, 164, 180), (0, 0)),
            (int(1.3 * S), (65, 8, 8), (int(1.0 * S), int(1.0 * S))),
            (int(1.3 * S), (98, 90, 41), (int(0.5 * S), int(0.5 * S))),
            (int(1.35 * S), (238, 255, 180), (0, 0)),
            (0, None, (0, 0))]


def build_small():
    """Small logo 0x09CDE4 (240x56 4bpp, music-staff band): hollow kana with a pale-yellow ring and
    a dark drop edge -> the same hollow style in English."""
    idx, pal = sm.load(SMALL)
    H, W = idx.shape
    rgb = pal[idx]
    reg = np.zeros(idx.shape, bool)
    reg[2:54, 34:214] = True
    txt = sm.dilate(np.isin(idx, list(SM_TEXT)) & reg, 4) & reg  # incl. the kana's blue glow
    known = ~txt & (idx != 0)
    rgb = sm.inpaint_rows(rgb, known, txt)
    allow = set(range(1, 16))
    bgset = {1, 2, 3, 4, 6, 15}
    out = idx.copy()
    q = sm.quantize(rgb, pal, bgset)
    out[txt] = q[txt]
    # glow blended; ring, drop edge and hollow interior as crisp 1-px lines like the kana
    def lay(layers):
        c, L = word(W, H, 38.0, 207.0, 41.0, lambda t: layers, k_big=1.45, track=0.03, SX=0.72)
        r_, a_ = sm.downscale(c, W, H)
        a_[~reg] = 0
        return r_, a_, L
    gr, ga, L = lay(small_layers(0)[:2] + [(0, None, (0, 0))])
    out = sm.compose(out, pal, pal[out], gr, ga, allow, reg)
    _, a_in, _ = lay([(0, (0, 0, 0), (0, 0))])
    _, a_sh, _ = lay([(int(1.3 * S), (0, 0, 0), (int(1.0 * S), int(1.0 * S)))])
    _, a_rg, _ = lay([(int(1.35 * S), (0, 0, 0), (0, 0))])
    inner = a_in >= 0.5
    out[(a_sh >= 0.45) & ~inner] = 14
    out[(a_rg >= 0.2) & (a_rg < 0.5) & ~inner & (out != 14)] = 13
    out[(a_rg >= 0.5) & ~inner] = 7
    sm.save(SMALL, out, pal)
    return L


def sheet(path):
    a = Image.open(os.path.join(sm.JA, NAME + '.png')).convert('RGB').crop((10, 78, 226, 150))
    b = Image.open(os.path.join(sm.EN, NAME + '.png')).convert('RGB').crop((10, 78, 226, 150))
    z = 4
    S_ = Image.new('RGB', (a.width * z, a.height * z * 2 + 8 + a.height * 2 + 4), (255, 0, 255))
    S_.paste(a.resize((a.width * z, a.height * z), Image.NEAREST), (0, 0))
    S_.paste(b.resize((a.width * z, a.height * z), Image.NEAREST), (0, a.height * z + 4))
    y = a.height * z * 2 + 8
    S_.paste(a, (0, y)); S_.paste(b, (a.width + 8, y))
    S_.save(path)


if __name__ == '__main__':
    L = build()
    print('title em', round(L, 2))
    print('small logo em', round(build_small(), 2))
    if '--sheet' in sys.argv:
        sheet(sys.argv[sys.argv.index('--sheet') + 1])
