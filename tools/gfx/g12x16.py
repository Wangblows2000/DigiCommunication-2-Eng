"""Results-screen digit font g12x16 (4bpp MFM 0xD823EC, 16x16 row-linear cells, codes 0x20..0x3F):
adds ',' 0x2C, '.' 0x2E, 'M' 0x3C, 'B' 0x3D for the English "118.95M" Shop Points value
(tools/asm/points.asm). Glyphs are drawn as a fill mask in the digits' style: fill 4, 8-neighbour
outline e, shadow d one pixel down-right, light corner c on the top-left of each stroke run.
usage: g12x16.py   (reads work/gfx/ja/font4/D823EC.png, writes gfx/en/font4/D823EC.png)"""
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
JA = os.path.join(ROOT, 'work', 'gfx', 'ja', 'font4', 'D823EC.png')
EN = os.path.join(ROOT, 'gfx', 'en', 'font4', 'D823EC.png')
FILL, LIGHT, OUT, SHADOW = 4, 12, 14, 13
# fill masks: (top row, left col) + rows; digits fill rows 1..12, cols 1..8
GLYPHS = {
    0x2E: (10, 3, ['###', '###', '###']),
    0x2C: (10, 3, ['###', '###', '###', '.##', '##.']),
    0x3C: (1, 1, ['##.....##',
                  '###...###',
                  '####.####',
                  '#########',
                  '##.###.##',
                  '##..#..##',
                  '##.....##',
                  '##.....##',
                  '##.....##',
                  '##.....##',
                  '##.....##',
                  '##.....##']),
    0x3D: (1, 1, ['######..',
                  '#######.',
                  '##...###',
                  '##....##',
                  '##...###',
                  '#######.',
                  '#######.',
                  '##...###',
                  '##....##',
                  '##...###',
                  '########',
                  '#######.']),
}


def draw(top, left, rows):
    px = [[0] * 16 for _ in range(16)]
    fill = {(left + x, top + y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == '#'}
    out = {(x + dx, y + dy) for x, y in fill for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - fill
    sh = {(x + 1, y + 1) for x, y in out | fill} - out - fill
    for s, v in ((sh, SHADOW), (out, OUT), (fill, FILL)):
        for x, y in s:
            if 0 <= x < 16 and 0 <= y < 16:
                px[y][x] = v
    for x, y in fill:  # light top-left corner like the digits' "c"
        if (x - 1, y) not in fill and (x, y - 1) not in fill and (x + 1, y) in fill:
            px[y][x] = LIGHT
    return px


def main():
    im = Image.open(JA).copy()
    for code, (top, left, rows) in GLYPHS.items():
        g = code - 0x20
        px = draw(top, left, rows)
        for y in range(16):
            for x in range(16):
                im.putpixel((g * 16 + x, y), px[y][x])
    os.makedirs(os.path.dirname(EN), exist_ok=True)
    im.save(EN)
    print(EN)


if __name__ == '__main__':
    main()
