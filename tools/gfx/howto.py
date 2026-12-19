"""Minigame instruction screens (4 x 240x160 8bpp): title + speech box with controls (cyan),
a red lead line and white body text, all with a 1px lower-right shadow like the original.
Clears the title band and the box interior, wraps the English to the box and writes a spec.
usage: howto.py OUT.json"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw

SCREENS = [
    ('0b01928_240x160', 'Not Even Good to Eat, nyo',
     ['↑↓: Change Lanes', 'A Button: Dash'],
     "Run if you don't want to die, gema!",
     "If the chomping monster chasing you eats you, it's game over, gema. "
     "Keep running to the ends of the earth, gemaaa!"),
    ('0b03b0c_240x160', 'Aerial Acrobatics!',
     ['←→: Move Left/Right', 'A Button: Hover'],
     'Grab lots of the sweets floating in the sky, gema!',
     "If time runs out before you land, it's game over, gema. "
     'The trick is to grab the sweets in a rush, without hurrying, gema.'),
    ('0b05f54_240x160', 'Cherry Blossoms & Caterpillars, nyu',
     ['←→: Move Left/Right'],
     'Catch petals, dodge caterpillars, gema!',
     "3 caterpillar hits and it's game over, gema. "
     'Catch petals in a row to rack up points, gema!'),
    ('0b07f28_240x160', 'Fukuwarai',
     ['A Button: Stop the slot', '          and set the part'],
     'Pick parts with the slot and make a funny face, gema!',
     'You can save the weird faces you make, gema. '
     "Normal faces can be saved too, so don't worry, gema!"),
]
FONT, SP, LH = 'k10', 1, 13
CYAN, CYAN_S = 39, 18
RED, RED_S = 30, 21
BODY, BODY_S = 44, 20
TITLE = [[0, 37], [3, 36], [6, 45], [9, 32]]
NARROW_W, WIDE_W = 136, 222  # left column beside the speech tail (y < 62), full box below


def width(t):
    return len(redraw.render_line(t, FONT, SP)[0][0]) + 1


def wrap(text, w):
    out, cur = [], ''
    for word in text.split(' '):
        t = (cur + ' ' + word).strip()
        if width(t) <= w:
            cur = t
        else:
            out.append(cur)
            cur = word
    out.append(cur)
    return out


def main():
    specs = []
    for name, title, ctrl, lead, body in SCREENS:
        tf = 'ttf:Inter-ExtraBold.otf:16'
        tw = len(redraw.render_line(title, tf, 1)[0][0])
        if tw > 224:
            tf += ':%.2f:1.0' % (int(224 / tw * 100) / 100)
        ops =[{'op': 'fill', 'rect': [0, 0, 239, 30], 'i': 0},
               {'op': 'fill', 'rect': [7, 35, 144, 152], 'i': 0},
               {'op': 'fill', 'rect': [145, 62, 232, 152], 'i': 0},
               {'op': 'text', 'text': title, 'font': tf, 'sp': 1,
                'rect': [6, 2, 233, 28], 'align': 'l' if len(title) > 12 else 'c', 'i': 37, 'grad': TITLE,
                's': 20, 'sdx': 1, 'sdy': 1}]
        y = 38

        def put(t, c, s):
            nonlocal y
            lim = NARROW_W if y < 60 else WIDE_W
            if width(t) > lim:
                raise SystemExit('%s: line too wide at y=%d: %r' % (name, y, t))
            ops.append({'op': 'text', 'text': t, 'font': FONT, 'sp': SP, 'rect': [10, y, 10 + lim, y + 11],
                        'align': 'l', 'valign': 't', 'trim': False, 'i': c, 's': s, 'sdx': 1, 'sdy': 1})
            y += LH

        def para(text, c, s):
            cur = ''
            for word in text.split(' '):
                t = (cur + ' ' + word).strip()
                if width(t) <= (NARROW_W if y < 60 else WIDE_W):
                    cur = t
                else:
                    put(cur, c, s)
                    cur = word
            put(cur, c, s)

        for t in ctrl:
            put(t, CYAN, CYAN_S)
        y += 3
        para(lead, RED, RED_S)
        y += 3
        para(body, BODY, BODY_S)
        if y > 156:
            raise SystemExit('%s: text runs past the box (y=%d)' % (name, y))
        specs.append({'name': name, 'ops': ops})
    json.dump(specs, open(sys.argv[1], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
