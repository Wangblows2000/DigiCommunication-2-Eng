"""Per-glyph 16x16 phrase cells (MBM 0xFD198..0xFEA44): each kana of a Fukuwarai phrase or part
label is its own 16x16 MBM, shown as consecutive 16 px sprites (left to right). The English phrase
is drawn across the whole strip (n*16 px) and cut back into the n cells.
Style: fill 0xC (white), outline 0xF (navy), index 0 transparent. 0xFD114 is the cursor (no text).
usage: phrases.py [--sheet OUT.png]  -> gfx/en/mbm/<cell>.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

PHRASES = [  # (Japanese, English, cells, bold, letter spacing); questions: bold h6x12 centred,
    # part labels (left-aligned at screen x 8): h5x10 so "Right Eye" fits 3 cells with spacing
    ('セーブする？', 'Save?', '0fd198 0fd218 0fd270 0fd2ec 0fd368 0fd3ec', 1, 1),
    ('もう一回やる？', 'Play Again?', '0fd464 0fd4e0 0fd55c 0fd5b4 0fd638 0fd6b8 0fd73c', 1, 1),
    ('キャラをえらぶにょ', 'Pick a Character, nyo', '0fd7b4 0fd834 0fd8a8 0fd924 0fd9a8 0fda28 0fdaa8 0fdb2c 0fdbac', 1, 1),
    ('さっさとえらぶにょ', 'Hurry Up and Pick, nyo', '0fdc20 0fdca0 0fdd18 0fdd98 0fde14 0fde94 0fdf14 0fdf98 0fe018', 1, 1),
    ('みぎめ', 'Right Eye', '0fe08c 0fe110 0fe194', 0, 1),
    ('ひだりめ', 'Left Eye', '0fe21c 0fe2a0 0fe328 0fe3a4', 0, 1),
    ('みぎまゆ', 'Right Brow', '0fe42c 0fe4b0 0fe534 0fe5b4', 0, 1),
    ('ひだりまゆ', 'Left Brow', '0fe638 0fe6bc 0fe744 0fe7c0 0fe840', 0, 1),
    ('はな', 'Nose', '0fe8c4 0fe948', 0, 1),
    ('くち', 'Mouth', '0fe9cc 0fea44', 0, 1),
]


def cellname(c):
    return '0' + c + '_16x16'


def main():
    done = []
    for ja, en, cells, bold, sp in PHRASES:
        cells = cells.split()
        W = 16 * len(cells)
        px = [[0] * W for _ in range(16)]
        o = {'text': en, 'font': 'h6x12' if bold else 'h5x10', 'bold': bold, 'sp': sp, 'rect': [0, 1, W - 1, 14],
             'align': 'c' if bold else 'l', 'i': 0xC, 'o': 0xF, 'o8': True}
        redraw.op_text(px, o)
        pal = redraw.load(cellname(cells[0]))[1]
        for k, c in enumerate(cells):
            redraw.save(cellname(c), [r[16 * k:16 * k + 16] for r in px], pal)
            done.append(cellname(c))
        print('%s -> %s (%d px of %d)' % (ja, en, o['_bbox'][2] + 1, W))
    if '--sheet' in sys.argv:
        redraw.compare(done, sys.argv[sys.argv.index('--sheet') + 1], 4)


if __name__ == '__main__':
    main()
