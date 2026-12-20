"""Big banner sheet MBM 0xD7CBC4 (448x32) in English: A-Z (8x32 each, columns 20-45), ",!-.?+"
(columns 46-51) and W / L in the old 勝 / 敗 cells (16x32, columns 52-55), in the digits' style:
navy 1 px outline, fill with the digits' per-row white->lavender gradient. Layout: docs/re/graphics-banner.md
(tools/banner.py glyphs()). Letters are drawn from a TTF rendered large, squeezed and box-downscaled
into the cell, then quantized to the sheet's palette. Digits 0-9 (columns 0-19) stay as they are.
usage: bannerfont.py [--sheet OUT.png]   -> gfx/en/mbm/0d7cbc4_448x32.png"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

NAME = '0d7cbc4_448x32'
FONT = 'Inter-ExtraBold.otf'
NAVY, DARK = 4, 9
LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
PUNCT = ',!-.?+'


def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def gradient(px, pal):
    """Mean fill colour per row over the digit cells (light pixels only)."""
    g = {}
    for y in range(32):
        cs = [pal[3 * v:3 * v + 3] for v in px[y][:160] if v and lum(pal[3 * v:3 * v + 3]) > 150]
        if cs:
            g[y] = tuple(sum(c[i] for c in cs) / len(cs) for i in range(3))
    last = None
    for y in range(32):  # fill gaps
        if y in g:
            last = g[y]
        elif last:
            g[y] = last
    first = next(g[y] for y in range(32) if y in g)
    return {y: g.get(y, first) for y in range(32)}


H2 = '##..##'
PIX = {
    'A': ['.####.'] + [H2] * 4 + ['######'] + [H2] * 6,
    'B': ['#####.', H2, H2, H2, '##.##.', '#####.', H2, H2, H2, H2, H2, '#####.'],
    'C': ['.####.', H2, H2] + ['##....'] * 6 + [H2, H2, '.####.'],
    'D': ['####..', '##.##.'] + [H2] * 8 + ['##.##.', '####..'],
    'E': ['######'] + ['##....'] * 4 + ['#####.'] + ['##....'] * 5 + ['######'],
    'F': ['######'] + ['##....'] * 4 + ['#####.'] + ['##....'] * 6,
    'G': ['.####.', H2, H2, '##....', '##....', '##.###'] + [H2] * 5 + ['.####.'],
    'H': [H2] * 5 + ['######'] + [H2] * 6,
    'I': ['######'] + ['..##..'] * 10 + ['######'],
    'J': ['..####'] + ['...##.'] * 7 + ['##.##.', '##.##.', '##.##.', '.###..'],
    'K': [H2, H2, '##.##.', '##.##.', '####..', '###...', '####..', '##.##.', '##.##.', H2, H2, H2],
    'L': ['##....'] * 11 + ['######'],
    'M': ['#....#', '##..##', '######', '######', '#.##.#', '#.##.#'] + ['#....#'] * 6,
    'N': [H2] + ['###.##'] * 3 + ['####.#'.replace('#.#', '###')] + ['##.###'] * 4 + [H2] * 3,
    'O': ['.####.'] + [H2] * 10 + ['.####.'],
    'P': ['#####.'] + [H2] * 4 + ['#####.'] + ['##....'] * 6,
    'Q': ['.####.'] + [H2] * 8 + ['##.###', '##..##', '.#####'],
    'R': ['#####.'] + [H2] * 4 + ['#####.', '##.##.', '##.##.'] + [H2] * 4,
    'S': ['.####.', H2, H2, '##....', '###...', '.####.', '...###', '....##', '....##', H2, H2, '.####.'],
    'T': ['######'] + ['..##..'] * 11,
    'U': [H2] * 11 + ['.####.'],
    'V': [H2] * 7 + ['.#..#.', '.#..#.', '.####.', '..##..', '..##..'],
    'W': ['#....#'] * 6 + ['#.##.#', '#.##.#', '######', '######', '##..##', '#....#'],
    'X': [H2, H2, H2, '.#..#.', '.####.', '..##..', '..##..', '.####.', '.#..#.', H2, H2, H2],
    'Y': [H2] * 4 + ['.#..#.', '.####.'] + ['..##..'] * 6,
    'Z': ['######', '....##', '....##', '...##.', '...##.', '..##..', '..##..', '.##...', '.##...',
          '##....', '##....', '######'],
    ',': ['......'] * 9 + ['..##..', '..##..', '.##...'],
    '!': ['..##..'] * 8 + ['......', '......', '..##..', '..##..'],
    '-': ['......'] * 5 + ['.####.'] + ['......'] * 6,
    '.': ['......'] * 10 + ['..##..', '..##..'],
    '?': ['.####.', H2, H2, '....##', '...##.', '..##..', '..##..', '..##..', '......', '......',
          '..##..', '..##..'],
    '+': ['......'] * 3 + ['..##..', '..##..', '######', '..##..', '..##..'] + ['......'] * 4,
}
BIG = {
    'W': ['##...##'] * 8 + ['##.#.##', '##.#.##', '##.#.##', '#######', '###.###', '.#...#.'],
    'L': ['##.....'] * 13 + ['#######'],
}


def mask(rows, x0, y0, sx, sy, w=8):
    """Coverage grid (32 rows x w) from an ASCII mask scaled by (sx, sy), top-left at (x0, y0)."""
    grid = [[0.0] * w for _ in range(32)]
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch == '#':
                for dy in range(sy):
                    for dx in range(sx):
                        grid[y0 + r * sy + dy][x0 + c * sx + dx] = 1.0
    return grid


def coverage(ch, w, cap, top, cellh=32, wmax=None):
    """Coverage grid (cellh rows x w cols, floats) for ch: cap height `cap` px, cap top at row `top`."""
    hi = 256
    font = ImageFont.truetype(redraw.fontpath(FONT), hi)
    hb = font.getbbox('H')
    capH = hb[3] - hb[1]
    s = cap / capH
    l, t, r, b = font.getbbox(ch)
    im = Image.new('L', (r - l + 8, b - t + 8), 0)
    ImageDraw.Draw(im).text((4 - l, 4 - t), ch, font=font, fill=255)
    im = im.crop(im.getbbox())
    nat_w = im.width * s
    tw = max(1, min(wmax or w, round(nat_w * 0.62)))
    th = max(1, round(im.height * s))
    small = im.resize((tw, th), Image.BOX)
    y0 = top + round((t - hb[1]) * s)
    x0 = (w - tw) // 2
    grid = [[0.0] * w for _ in range(cellh)]
    for y in range(th):
        for x in range(tw):
            Y = y0 + y
            if 0 <= Y < cellh:
                grid[Y][x0 + x] = small.getpixel((x, y)) / 255
    return grid


def draw_cell(px, pal, X, w, grid, grad, q):
    for y in range(32):
        for x in range(w):
            px[y][X + x] = 0
    for y in range(32):
        for x in range(w):
            c = grid[y][x]
            nb = max(grid[yy][xx] for yy in range(max(0, y - 1), min(32, y + 2))
                     for xx in range(max(0, x - 1), min(w, x + 2)))
            if c >= 0.45:
                k = min(1.0, (c - 0.3) / 0.55)
                n = pal[3 * NAVY:3 * NAVY + 3]
                col = tuple(n[i] * (1 - k) + grad[y][i] * k for i in range(3))
                px[y][X + x] = q(col)
            elif nb >= 0.45 or c > 0.12:
                px[y][X + x] = NAVY
            elif nb > 0.2:
                px[y][X + x] = DARK


def build():
    px, pal = redraw.load(NAME)
    grad = gradient(px, pal)
    used = sorted({v for r in px for v in r} - {0})
    light = [i for i in used if lum(pal[3 * i:3 * i + 3]) > 60 and abs(pal[3 * i] - pal[3 * i + 2]) < 60
             and pal[3 * i + 2] >= pal[3 * i]] + [NAVY, DARK, 8, 13, 11, 12]
    cache = {}

    def q(c):
        c = tuple(int(v) for v in c)
        if c not in cache:
            cache[c] = min(light, key=lambda i: sum((pal[3 * i + k] - c[k]) ** 2 for k in range(3)))
        return cache[c]

    # letters: hand-made 6x12 fill masks, rows doubled -> 6x24 at x 1..6, rows 6..29 (outline around)
    for i, ch in enumerate(LETTERS + PUNCT):
        draw_cell(px, pal, (20 + i) * 8, 8, mask(PIX[ch], 1, 6, 1, 2), grad, q)
    # W / L for the win/loss composer: digit size, 7x14 masks doubled both ways -> 14x28 rows 2..29
    for k, ch in enumerate('WL'):
        draw_cell(px, pal, 416 + 16 * k, 16, mask(BIG[ch], 1, 2, 2, 2, w=16), grad, q)
    redraw.save(NAME, px, pal)
    return px, pal


def main():
    build()
    if '--sheet' in sys.argv:
        out = sys.argv[sys.argv.index('--sheet') + 1]
        ims = [Image.open(os.path.join(d, NAME + '.png')).convert('RGB') for d in (redraw.JA, redraw.EN)]
        S = Image.new('RGB', (448 * 3, 32 * 3 * 2 + 6), (255, 0, 255))
        for k, im in enumerate(ims):
            S.paste(im.resize((448 * 3, 96), Image.NEAREST), (0, k * 102))
        S.save(out)
    print('drew', NAME)


if __name__ == '__main__':
    main()
