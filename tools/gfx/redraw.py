"""Redraw lettering in extracted MBM images from JSON specs.

usage: redraw.py SPEC.json [SPEC..] [--only NAME] [--sheet OUT.png]
Spec: list of {"name": "0ab43a4_240x160", "src": optional other image name to start from, "ops": [...]}
Source: work/gfx/ja/mbm/<name>.png (indices); output gfx/en/mbm/<name>.png.
Ops (rects are [x0,y0,x1,y1] inclusive):
  fill {rect, i}                        solid fill
  rowfill {rect, side: l|r}             each row = pixel just outside the rect on that side
  colfill {rect, side: t|b}
  copy {rect, to:[x,y], from: name?}    copy original pixels (from another image if given)
  erase {rect, ink:[idx..], grow:n}     pixels with ink indices (dilated by grow) -> nearest other pixel in row
  bgfill {rect, bg:[idx..]}             per row: non-bg pixels between the first and last bg pixel -> nearest bg
  pixels {i, pts:[[x,y]..]}
  text {text, font, rect, i (fill), o (outline idx), o8 (bool), s (shadow idx), sdx, sdy,
        align: c|l|r, valign: c|t|b, sp (letter spacing), lines (list) / lh (line height),
        grad: [[row, idx]..] (rows from text top), grady: [[y, idx]..] (absolute), bold: 1,
        rings: [[idx, radius]..] (outer first), s/sdx/sdy shadow}
  ellipse {c:[cx,cy], r:[a,b], i}
  aatext {text|lines, font: ttf:.., rect, ramp:[faint..ink], sx, cut}
     font: game font name (k12, k10, h6x12, h5x10, h4x8) or "ttf:FILE:SIZE" (fonts/ dir).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamefont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
JA = os.path.join(ROOT, 'work', 'gfx', 'ja', 'mbm')
EN = os.path.join(ROOT, 'gfx', 'en', 'mbm')
FONTDIR = os.path.join(ROOT, 'fonts')


def load(name, d=JA):
    from PIL import Image
    im = Image.open(os.path.join(d, name + '.png'))
    w, h = im.size
    data = list(im.getdata())
    return [data[y * w:(y + 1) * w] for y in range(h)], im.getpalette()


def R(r, px):
    h, w = len(px), len(px[0])
    x0, y0, x1, y1 = r
    return max(0, x0), max(0, y0), min(w - 1, x1), min(h - 1, y1)


_ttf = {}


def ttf_glyph(spec, ch):
    from PIL import Image, ImageDraw, ImageFont
    parts = spec.split(':')  # ttf:FILE:SIZE[:SX:SY] (scale factors, smooth resize then threshold)
    f, size = parts[1], parts[2]
    sx, sy = (float(parts[3]), float(parts[4])) if len(parts) > 4 else (1.0, 1.0)
    key = (f, int(size))
    if key not in _ttf:
        _ttf[key] = ImageFont.truetype(os.path.join(FONTDIR, f), int(size))
    font = _ttf[key]
    asc, desc = font.getmetrics()
    H = asc + desc
    if ch == ' ':
        sp = max(2, int(int(size) * sx) // 4)
        return [[0] * sp for _ in range(int(H * sy))], sp
    im = Image.new('L', (int(size) * 2, H), 0)
    dr = ImageDraw.Draw(im)
    if sx == 1.0 and sy == 1.0:
        dr.fontmode = '1'
    dr.text((int(size) // 2, 0), ch, font=font, fill=255)
    if sx != 1.0 or sy != 1.0:
        im = im.resize((max(1, round(im.width * sx)), max(1, round(H * sy))), Image.LANCZOS)
        H = im.height
    rows = [[1 if im.getpixel((x, y)) > 127 else 0 for x in range(im.width)] for y in range(H)]
    cols = [x for x in range(im.width) if any(r[x] for r in rows)]
    if not cols:
        return [[0] * 2 for _ in range(H)], 2
    return [r[cols[0]:cols[-1] + 1] for r in rows], cols[-1] - cols[0] + 1


CUSTOM = {  # glyphs missing from the game fonts, drawn by hand (top-aligned to a 10px cell)
    '♥': (None, ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...']),
    "'": (0, ['#', '#', '#']),
}


def glyph(font, ch):
    if font in ('tiny', 'tinyc'):  # tools/gfx/tiny.py 5-row caps (tinyc = condensed)
        import tiny
        g = (tiny.FC if font == 'tinyc' else tiny.F)[ch.upper()]
        return [[1 if c == '#' else 0 for c in r] for r in g], len(g[0])
    if ch in CUSTOM and not font.startswith('ttf:') and not (ch == "'" and font != 'k10'):
        top, art = CUSTOM[ch]
        rows = [[1 if c == '#' else 0 for c in r] for r in art]
        _, h, _ = gamefont.load(font)
        if top is None:
            top = max(0, (h - len(rows)) // 2 - 1)
        full = [[0] * len(rows[0]) for _ in range(top)] + rows
        full += [[0] * len(rows[0]) for _ in range(h - len(full))]
        return full[:h], len(rows[0])
    if font.startswith('ttf:'):
        return ttf_glyph(font, ch)
    try:
        return gamefont.glyph(font, ch)
    except KeyError:
        alt = {"'": '’', '"': '”', '~': '～'}.get(ch)
        if not alt:
            raise
        return gamefont.glyph(font, alt)


def render_line(text, font, sp=1, bold=0, kern=None):
    gl = [glyph(font, c) for c in text]
    H = len(gl[0][0])
    W = sum(a + bold for _, a in gl) + sp * (len(gl) - 1) + sum((kern or {}).values())
    m = [[0] * W for _ in range(H)]
    x = 0
    for k, (rows, a) in enumerate(gl):
        # W / w: bolding would fill the 1-px gaps between the diagonals (reads as a barred W);
        # those pixels stay thin
        smart = bold and text[k] in 'WwM'  # M: bolded diagonals read as "Il" (titles list)
        for y in range(H):
            for xx, v in enumerate(rows[y]):
                if v:
                    gap = smart and xx + 2 < len(rows[y]) and rows[y][xx + 2]
                    for b in range(1 if gap else bold + 1):
                        m[y][x + xx + b] = 1
        x += a + bold + sp + (kern or {}).get(k, 0)
    # trim blank rows
    ys = [y for y in range(H) if any(m[y])]
    return m, (ys[0], ys[-1]) if ys else (0, H - 1)


def op_text(px, o):
    lines = o.get('lines') or [o['text']]
    font = o['font']
    # 'kern': per-line {glyph index: extra advance} (JSON keys are strings)
    kerns = [{int(k): v for k, v in (kd or {}).items()} for kd in o.get('kern', [None] * len(lines))]
    rend = [render_line(t, font, o.get('sp', 1), o.get('bold', 0), kerns[i] or None)
            for i, t in enumerate(lines)]
    x0, y0, x1, y1 = o['rect']
    pad = max([1 if o.get('o') is not None else 0] + [r for _, r in o.get('rings', [])])
    if o.get('trim', True):
        boxes = [(m, a, b) for m, (a, b) in rend]
    else:
        boxes = [(m, 0, len(m) - 1) for m, _ in rend]
    lh = o.get('lh') or max(b - a + 1 for _, a, b in boxes) + 2 * pad + o.get('lgap', 0)
    total = lh * (len(boxes) - 1) + (boxes[-1][2] - boxes[-1][1] + 1)
    va = o.get('valign', 'c')
    ty = y0 + pad if va == 't' else (y1 - pad - total + 1 if va == 'b' else y0 + ((y1 - y0 + 1) - total) // 2)
    ty += o.get('dy', 0)
    ink = set()
    pcol = {}  # per-glyph colours ('colors': cycled list) and vertical wave ('wave': cycled dy list)
    import bisect
    for li, (m, a, b) in enumerate(boxes):
        W = len(m[0])
        al = o.get('align', 'c')
        tx = x0 + pad if al == 'l' else (x1 - pad - W + 1 if al == 'r' else x0 + ((x1 - x0 + 1) - W + (o.get('cbias', 0))) // 2)
        tx += o.get('dx', 0)
        yy = ty + li * lh
        starts, sx = [], 0
        for ch in lines[li]:
            starts.append(sx)
            sx += glyph(font, ch)[1] + o.get('bold', 0) + o.get('sp', 1)
        for y in range(a, b + 1):
            for x in range(W):
                if m[y][x]:
                    k = bisect.bisect_right(starts, x) - 1
                    wy = o['wave'][k % len(o['wave'])] if o.get('wave') else 0
                    ink.add((tx + x, yy + y - a + wy, y - a))
                    if o.get('colors'):
                        pcol[(tx + x, yy + y - a + wy)] = o['colors'][k % len(o['colors'])]
    H, Wd = len(px), len(px[0])
    pts = {(x, y) for x, y, _ in ink}
    if o.get('s') is not None:
        dx, dy = o.get('sdx', 1), o.get('sdy', 1)
        sh = {(x + dx, y + dy) for x, y in pts}
        if o.get('o') is not None:
            sh |= {(x + dx + ex, y + dy + ey) for x, y in pts for ex in (-1, 0, 1) for ey in (-1, 0, 1)
                   if o.get('o8', True) or ex == 0 or ey == 0}
        for x, y in sh:
            if 0 <= x < Wd and 0 <= y < H:
                px[y][x] = o['s']
    if o.get('extrude'):  # [dx, dy, idx, grow]: solid 3D extrusion of the text grown by `grow`
        edx, edy, eidx, eg = o['extrude']
        n = max(abs(edx), abs(edy))
        grown = {(x + ex, y + ey) for x, y in pts for ex in range(-eg, eg + 1) for ey in range(-eg, eg + 1)
                 if ex * ex + ey * ey <= eg * eg + eg}
        for k in range(1, n + 1):
            ox, oy = round(edx * k / n), round(edy * k / n)
            for x, y in grown:
                if 0 <= x + ox < Wd and 0 <= y + oy < H:
                    px[y + oy][x + ox] = eidx
    for idx, rad in sorted(o.get('rings', []), key=lambda t: -t[1]):
        offs = [(ex, ey) for ex in range(-rad, rad + 1) for ey in range(-rad, rad + 1)
                if ex * ex + ey * ey <= rad * rad + (rad if o.get('square') else 0)]
        for x, y in pts:
            for ex, ey in offs:
                if 0 <= x + ex < Wd and 0 <= y + ey < H:
                    px[y + ey][x + ex] = idx
    if o.get('o') is not None:
        for x, y in pts:
            for ex in (-1, 0, 1):
                for ey in (-1, 0, 1):
                    if not o.get('o8', True) and ex and ey:
                        continue
                    if 0 <= x + ex < Wd and 0 <= y + ey < H:
                        px[y + ey][x + ex] = o['o']
    grad = o.get('grad')
    grady = o.get('grady')  # absolute rows: [[y, idx], ..] ascending
    for x, y, r in ink:
        if 0 <= x < Wd and 0 <= y < H:
            c = pcol.get((x, y), o['i'])
            if grad:
                for row, idx in grad:
                    if r >= row:
                        c = idx
            if grady:
                for row, idx in grady:
                    if y >= row:
                        c = idx
            px[y][x] = c
    bx = [x for x, _ in pts] or [0]
    by = [y for _, y in pts] or [0]
    o['_bbox'] = (min(bx) - pad, min(by) - pad, max(bx) + pad, max(by) + pad)
    if min(bx) - pad < x0 or max(bx) + pad > x1 or min(by) - pad < y0 or max(by) + pad > y1:
        print('  WARN text %r overflows rect %s: ink %s' % (o.get('text') or lines, o['rect'], o['_bbox']))


def op_aatext(px, o):
    """Antialiased TTF text: coverage mapped onto a palette ramp (ramp[0] faintest .. ramp[-1] ink).
    Lines centred in rect. Optional 'sx' horizontal squash factor."""
    from PIL import Image, ImageDraw, ImageFont
    _, f, size = o['font'].split(':')
    font = ImageFont.truetype(os.path.join(FONTDIR, f), int(size))
    lines = o.get('lines') or [o['text']]
    covs = []
    for t in lines:
        l, tp, r, b = font.getbbox(t)
        im = Image.new('L', (r - l + 4, b - tp + 4), 0)
        ImageDraw.Draw(im).text((2 - l, 2 - tp), t, font=font, fill=255)
        if o.get('sx'):
            im = im.resize((max(1, int(im.width * o['sx'])), im.height), Image.LANCZOS)
        bb = im.getbbox()
        covs.append(im.crop(bb))
    x0, y0, x1, y1 = o['rect']
    lh = o.get('lh') or max(c.height for c in covs) + 2
    total = lh * (len(covs) - 1) + covs[-1].height
    ty = y0 + ((y1 - y0 + 1) - total) // 2 + o.get('dy', 0)
    ramp = o['ramp']
    for li, c in enumerate(covs):
        tx = x0 + ((x1 - x0 + 1) - c.width) // 2 + o.get('dx', 0)
        if o.get('align') == 'l':
            tx = x0 + o.get('dx', 0)
        yy = ty + li * lh
        if tx < x0 or tx + c.width - 1 > x1 or yy < y0 or yy + c.height - 1 > y1:
            print('  WARN aatext %r overflows %s' % (lines[li], o['rect']))
        for y in range(c.height):
            for x in range(c.width):
                v = c.getpixel((x, y))
                if v > o.get('cut', 24):
                    px[yy + y][tx + x] = ramp[min(len(ramp) - 1, v * len(ramp) // 256)]


def fontpath(f):
    for d in (FONTDIR, os.path.join(ROOT, 'gfx', 'fonts')):
        if os.path.exists(os.path.join(d, f)):
            return os.path.join(d, f)
    raise FileNotFoundError(f)


def op_aafit(px, pal, o):
    """Big TTF lettering rendered at high resolution, scaled down bilinearly into rect, blended over
    the image and quantized to the nearest palette colour (8bpp art; anti-aliased like the original).
    o: lines|text, font (file in fonts/ or gfx/fonts/), rect, color (idx|[r,g,b]), grad [[rgb top],
    [rgb bottom]] (fill gradient over the text height), outline (idx|rgb), ow (outline px at 1x),
    shadow (idx|rgb), sdx, sdy, sx (width factor), lh (line gap factor, 1.0), vertical (one char per
    line), angle (deg), align l|c|r, valign t|c|b, dx, dy, allow [idx..] (quantize set, default all
    but 0), thr (alpha below = untouched, 0.12), scale (fixed 1x px per high-res px, else fit), hi (64)."""
    from PIL import Image, ImageDraw, ImageFont
    hi = o.get('hi', 64)
    font = ImageFont.truetype(fontpath(o['font']), hi)
    lines = o.get('lines') or [o['text']]
    if o.get('vertical'):
        lines = [c for t in lines for c in t]

    def rgb(v):
        return tuple(pal[3 * v:3 * v + 3]) if isinstance(v, int) else tuple(v)

    def render(sw):
        ims = []
        for t in lines:
            l, tp, r, b = font.getbbox(t, stroke_width=sw)
            w, h = r - l + 4, b - tp + 4
            ma = Image.new('L', (w, h), 0)
            mf = Image.new('L', (w, h), 0)
            ts, ox = t, 0
            if o.get('only'):  # draw chars [a, b) of the line only, laid out as the whole line
                a_, b_ = o['only']
                ts, ox = t[a_:b_], font.getlength(t[:a_])
                ma.putpixel((2, 2), 1)  # keep the full line's ink box for cropping
                ma.putpixel((w - 3, h - 3), 1)
            ImageDraw.Draw(ma).text((2 - l + ox, 2 - tp), ts, font=font, fill=255, stroke_width=sw, stroke_fill=255)
            ImageDraw.Draw(mf).text((2 - l + ox, 2 - tp), ts, font=font, fill=255)
            ims.append((ma, mf))
        asc, desc = font.getmetrics()
        lh = int((asc + desc) * o.get('lh', 1.0)) if not o.get('vertical') else int(hi * o.get('lh', 1.0))
        W = max(a.getbbox()[2] - a.getbbox()[0] for a, _ in ims)
        H = lh * (len(ims) - 1) + ims[-1][0].height + 2 * sw
        A = Image.new('L', (W + 2 * sw + 8, H + 8), 0)
        F = Image.new('L', A.size, 0)
        for k, (ma, mf) in enumerate(ims):
            bb = ma.getbbox()
            lw = bb[2] - bb[0]
            al = o.get('align', 'c')
            x = 4 + (0 if al == 'l' else (W - lw if al == 'r' else (W - lw) // 2)) - bb[0]
            y = 4 + k * lh
            A.paste(255, (x, y), ma)
            F.paste(255, (x, y), mf)
        if o.get('angle'):
            A = A.rotate(o['angle'], Image.BICUBIC, expand=True)
            F = F.rotate(o['angle'], Image.BICUBIC, expand=True)
        bb = A.getbbox()
        return A.crop(bb), F.crop(bb)

    x0, y0, x1, y1 = o['rect']
    rw, rh = x1 - x0 + 1, y1 - y0 + 1
    sx = o.get('sx', 1.0)
    ow = o.get('ow', 1.0) if o.get('outline') is not None else 0
    A, F = render(0)
    s = o.get('scale') or min(rw / (A.width * sx + 2 * ow * 0 + 1e-9), rh / A.height)
    if ow:
        s0 = min((rw - 2 * ow) / (A.width * sx), (rh - 2 * ow) / A.height) if not o.get('scale') else s
        A, F = render(max(1, round(ow / s0)))
        s = o.get('scale') or min(rw / (A.width * sx), rh / A.height)
    tw, th = max(1, round(A.width * sx * s)), max(1, round(A.height * s))
    A = A.resize((tw, th), Image.BILINEAR, reducing_gap=None)
    F = F.resize((tw, th), Image.BILINEAR, reducing_gap=None)
    va, al = o.get('valign', 'c'), o.get('align', 'c')
    tx = x0 + (0 if al == 'l' else (rw - tw if al == 'r' else (rw - tw) // 2)) + o.get('dx', 0)
    ty = y0 + (0 if va == 't' else (rh - th if va == 'b' else (rh - th) // 2)) + o.get('dy', 0)
    allow = o.get('allow') or sorted({v for r in px for v in r} - {0} - set(o.get('deny', [])))
    pc = [(i, rgb(i)) for i in allow]
    cache = {}

    def q(c):
        c = tuple(int(round(v)) for v in c)
        if c not in cache:
            cache[c] = min(pc, key=lambda t: (t[1][0] - c[0]) ** 2 * 3 + (t[1][1] - c[1]) ** 2 * 4 + (t[1][2] - c[2]) ** 2 * 2)[0]
        return cache[c]

    Hh, Ww = len(px), len(px[0])
    thr = o.get('thr', 0.12)
    fill = rgb(o.get('color', 1))
    grad = o.get('grad')
    oc = rgb(o['outline']) if o.get('outline') is not None else fill
    base = [[rgb(v) for v in r] for r in px]
    if o.get('shadow') is not None:
        scol = rgb(o['shadow'])
        for y in range(th):
            for x in range(tw):
                a = A.getpixel((x, y)) / 255
                X, Y = tx + x + o.get('sdx', 1), ty + y + o.get('sdy', 1)
                if a > thr and 0 <= X < Ww and 0 <= Y < Hh:
                    b = base[Y][X]
                    base[Y][X] = tuple(b[i] * (1 - a) + scol[i] * a for i in range(3))
                    px[Y][X] = q(base[Y][X])
    for y in range(th):
        if grad:
            t = y / max(1, th - 1)
            fill = tuple(grad[0][i] * (1 - t) + grad[1][i] * t for i in range(3))
        for x in range(tw):
            a, f = A.getpixel((x, y)) / 255, F.getpixel((x, y)) / 255
            X, Y = tx + x, ty + y
            if a <= thr or not (0 <= X < Ww and 0 <= Y < Hh):
                continue
            if o.get('under') and px[Y][X] not in o['under']:  # draw behind: only over these indices
                continue
            b = base[Y][X]
            c = tuple(b[i] * (1 - a) + oc[i] * (a - f) + fill[i] * f for i in range(3))
            px[Y][X] = q(c)
    if tx < x0 or ty < y0 or tx + tw - 1 > x1 or ty + th - 1 > y1:
        print('  WARN aafit %r overflows %s' % (lines, o['rect']))


def _hull(pts):
    """Convex hull (monotone chain), counter-clockwise in image coords (y down: left turns > 0)."""
    if len(pts) < 3:
        return pts

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def apply(spec):
    px, pal = load(spec.get('src', spec['name']), dirs(spec)[0])
    orig = [r[:] for r in px]
    for o in spec['ops']:
        k = o['op']
        if k == 'fill':
            x0, y0, x1, y1 = R(o['rect'], px)
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    px[y][x] = o['i']
        elif k == 'rowfill':
            x0, y0, x1, y1 = R(o['rect'], px)
            for y in range(y0, y1 + 1):
                v = px[y][x0 - 1] if o.get('side', 'l') == 'l' else px[y][x1 + 1]
                for x in range(x0, x1 + 1):
                    px[y][x] = v
        elif k == 'colfill':
            x0, y0, x1, y1 = R(o['rect'], px)
            for x in range(x0, x1 + 1):
                v = px[y0 - 1][x] if o.get('side', 't') == 't' else px[y1 + 1][x]
                for y in range(y0, y1 + 1):
                    px[y][x] = v
        elif k == 'copy':
            src = load(o['from'])[0] if o.get('from') else orig
            x0, y0, x1, y1 = o['rect']
            tx, ty = o.get('to', [x0, y0])
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    px[ty + y - y0][tx + x - x0] = src[y][x]
        elif k == 'bgfill':  # sign boards: non-bg pixels between a row's first and last bg pixel
            x0, y0, x1, y1 = R(o['rect'], px)  # -> nearest bg pixel in the row (rim outside kept)
            bg = set(o['bg'])
            for y in range(y0, y1 + 1):
                xs = [x for x in range(x0, x1 + 1) if px[y][x] in bg]
                if not xs:
                    continue
                row = px[y][:]
                for x in range(xs[0], xs[-1] + 1):
                    if row[x] not in bg:
                        n = min(xs, key=lambda b: abs(b - x))
                        px[y][x] = row[n]
        elif k == 'erase':
            x0, y0, x1, y1 = R(o['rect'], px)
            ink = set(o['ink'])
            g = o.get('grow', 1)
            mask = set()
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if px[y][x] in ink:
                        for ey in range(-g, g + 1):
                            for ex in range(-g, g + 1):
                                if x0 <= x + ex <= x1 and y0 <= y + ey <= y1:
                                    mask.add((x + ex, y + ey))
            src = [r[:] for r in px]
            for x, y in mask:
                for dd in range(1, 64):
                    cands = [(x - dd, y), (x + dd, y)] if o.get('dir', 'h') == 'h' else [(x, y - dd), (x, y + dd)]
                    hit = [src[cy][cx] for cx, cy in cands
                           if 0 <= cx < len(px[0]) and 0 <= cy < len(px) and (cx, cy) not in mask]
                    if hit:
                        px[y][x] = hit[0]
                        break
        elif k == 'pfill':
            # each pixel <- original pixel of the same row, k periods to the right, outside the rect
            x0, y0, x1, y1 = R(o['rect'], px)
            P = o['period']
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    xs = x
                    while xs <= x1:
                        xs += P
                    px[y][x] = orig[y][xs]
        elif k == 'mfill':
            # label footprint only: pixels in rect with idx in `ink` (dilated by grow) <- original pixel
            # `period` to the right (then 2x, then to the left) that is outside the footprint
            x0, y0, x1, y1 = R(o['rect'], px)
            ink, g, P = set(o['ink']), o.get('grow', 1), o['period']
            hit = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if orig[y][x] in ink}
            mask = {(x + dx, y + dy) for x, y in hit for dx in range(-g, g + 1) for dy in range(-g, g + 1)
                    if x0 <= x + dx <= x1 and y0 <= y + dy <= y1}
            W = len(px[0])
            for x, y in mask:
                for sx in (x + P, x + 2 * P, x - P, x + 3 * P):
                    if 0 <= sx < W and (sx, y) not in mask:
                        px[y][x] = orig[y][sx]
                        break
        elif k == 'tilefill':
            # periodic background: rect filled from the original by period [pw,ph] anchored at sample [sx,sy]
            x0, y0, x1, y1 = R(o['rect'], px)
            sx, sy = o['sample']
            pw, ph = o['period']
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    px[y][x] = orig[sy + (y - sy) % ph][sx + (x - sx) % pw]
        elif k == 'blob':
            # rebuild a convex backdrop blob behind erased lettering: hull of the original pixels in
            # rect with idx in `blob`; inside -> nearest original blob pixel in the row, outside ->
            # nearest original non-blob/non-ink pixel; hull rim pixels -> `edge` idx if given
            x0, y0, x1, y1 = R(o['rect'], px)
            B = set(o['blob'])
            T = set(o.get('ink', []))
            cl = o.get('clear', 0)  # hull points at least `clear` px away from lettering ink (its AA
            # can share the blob colours)
            near = {(x + dx, y + dy) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if orig[y][x] in T
                    for dx in range(-cl, cl + 1) for dy in range(-cl, cl + 1)} if cl else set()
            pts = sorted({(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
                          if orig[y][x] in B and (x, y) not in near})
            hull = _hull(pts)

            def inside(x, y):
                n = len(hull)
                for i in range(n):
                    (ax, ay), (bx, by) = hull[i], hull[(i + 1) % n]
                    if (bx - ax) * (y - ay) - (by - ay) * (x - ax) < 0:
                        return False
                return True
            ins = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if inside(x, y)}
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    want_blob = (x, y) in ins
                    if (px[y][x] in B) == want_blob and px[y][x] not in T:
                        continue
                    if o.get('erased_only') and px[y][x] == orig[y][x] and orig[y][x] not in T:
                        # untouched backdrop stays (keeps unchanged tiles shared: tile budget)
                        continue
                    if want_blob and 'flat' in o:  # flat blob colour: identical tiles dedupe
                        px[y][x] = o['flat']
                        continue
                    ok = (lambda v, xx, yy: v in B and (xx, yy) in ins) if want_blob else \
                        (lambda v, xx, yy: v not in B and v not in T and v not in o.get('edges', []))
                    for dd in range(1, 128):
                        hit = [orig[y][cx] for cx in (x - dd, x + dd)
                               if x0 <= cx <= x1 and ok(orig[y][cx], cx, y)]
                        if not hit:
                            hit = [orig[cy][x] for cy in (y - dd, y + dd)
                                   if y0 <= cy <= y1 and ok(orig[cy][x], x, cy)]
                        if hit:
                            px[y][x] = hit[0]
                            break
            if 'edge' in o:
                for x, y in ins:
                    if any((x + dx, y + dy) not in ins for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        px[y][x] = o['edge']
        elif k == 'ellipse':
            # filled axis-aligned ellipse: c [cx, cy], r [a, b], i
            (cx, cy), (ea, eb) = o['c'], o['r']
            for y in range(len(px)):
                for x in range(len(px[0])):
                    if ((x - cx) / ea) ** 2 + ((y - cy) / eb) ** 2 <= 1:
                        px[y][x] = o['i']
        elif k == 'fillto':
            # per row: fill from x0 rightwards with i until an original pixel in `stop` (or x1)
            x0, y0, x1, y1 = R(o['rect'], px)
            st = set(o['stop'])
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if orig[y][x] in st:
                        break
                    px[y][x] = o['i']
        elif k == 'diamond':
            # rotated square |dx|/rx + |dy|/ry <= 1: c [cx, cy], r [rx, ry], i; optional edge idx, width 1
            (cx, cy), (rx, ry) = o['c'], o['r']
            for y in range(max(0, int(cy - ry)), min(len(px), int(cy + ry) + 2)):
                for x in range(max(0, int(cx - rx)), min(len(px[0]), int(cx + rx) + 2)):
                    d = abs(x - cx) / rx + abs(y - cy) / ry
                    if d <= 1:
                        px[y][x] = o['edge'] if o.get('edge') is not None and d > 1 - 1.5 / min(rx, ry) else o['i']
        elif k == 'pixels':
            for x, y in o['pts']:
                px[y][x] = o['i']
        elif k == 'text':
            if o.get('gradsrc'):  # grady from the original: commonest non-excluded index per row
                import collections
                g = o['gradsrc']
                ex = set(g['excl'])
                gy = []
                for y in range(len(orig)):
                    c = collections.Counter(v for v in orig[y][g.get('x0', 0):g.get('x1', len(orig[0]))] if v not in ex)
                    if c:
                        gy.append([y + g.get('shift', 0), c.most_common(1)[0][0]])
                o = dict(o, grady=gy)
            op_text(px, o)
        elif k == 'aatext':
            op_aatext(px, o)
        elif k == 'aafit':
            op_aafit(px, pal, o)
        elif k == 'poly':  # filled polygon {pts: [[x,y]..], i}
            from PIL import Image, ImageDraw
            m = Image.new('L', (len(px[0]), len(px)), 0)
            ImageDraw.Draw(m).polygon([tuple(p) for p in o['pts']], fill=255)
            for y in range(len(px)):
                for x in range(len(px[0])):
                    if m.getpixel((x, y)):
                        px[y][x] = o['i']
        elif k == 'keeptiles':
            # tile budget: 8x8 tiles where at most `max` pixels changed go back to the original tile
            for ty in range(0, len(px), 8):
                for tx in range(0, len(px[0]), 8):
                    d = [(x, y) for y in range(ty, ty + 8) for x in range(tx, tx + 8) if px[y][x] != orig[y][x]]
                    if 0 < len(d) <= o['max']:
                        for x, y in d:
                            px[y][x] = orig[y][x]
        elif k == 'snaptiles':
            # tile budget: a changed 8x8 tile in rect becomes the most similar tile of the original
            # picture (flips allowed) when at most `max` pixels differ, so it dedupes
            x0, y0, x1, y1 = R(o['rect'], px)
            H, W = len(px), len(px[0])
            lib = set()
            for ty in range(0, H, 8):
                for tx in range(0, W, 8):
                    t = tuple(tuple(orig[ty + y][tx:tx + 8]) for y in range(8))
                    if any(v in o.get('avoid', ()) for r in t for v in r):
                        continue
                    for v in (t, t[::-1], tuple(r[::-1] for r in t), tuple(r[::-1] for r in t[::-1])):
                        lib.add(v)
            for ty in range(y0 // 8 * 8, y1 + 1, 8):
                for tx in range(x0 // 8 * 8, x1 + 1, 8):
                    cur = tuple(tuple(px[ty + y][tx:tx + 8]) for y in range(8))
                    if cur in lib:
                        continue
                    best = min(lib, key=lambda t: sum(a != b for r, q in zip(t, cur) for a, b in zip(r, q)))
                    if sum(a != b for r, q in zip(best, cur) for a, b in zip(r, q)) <= o['max']:
                        for y in range(8):
                            px[ty + y][tx:tx + 8] = list(best[y])
        elif k == 'aaline':
            # anti-aliased strokes (hidden letter parts of thin script lettering): {paths: [[[x,y]..]..],
            # w: stroke px at 1x, i: colour idx, allow: [idx..] quantize set (default all but 0)}
            from PIL import Image, ImageDraw
            S = 8
            H, W = len(px), len(px[0])
            m = Image.new('L', (W * S, H * S), 0)
            d = ImageDraw.Draw(m)
            for p in o['paths']:
                pts = [((x + .5) * S, (y + .5) * S) for x, y in p]
                d.line(pts, fill=255, width=round(o['w'] * S), joint='curve')
                for q in pts:
                    r = o['w'] * S / 2
                    d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=255)
            m = m.resize((W, H), Image.BOX)
            col = pal[3 * o['i']:3 * o['i'] + 3]
            allow = o.get('allow') or list(range(1, len(pal) // 3))
            for y in range(H):
                for x in range(W):
                    a = m.getpixel((x, y)) / 255
                    if a < .15:
                        continue
                    b = pal[3 * px[y][x]:3 * px[y][x] + 3]
                    c = [b[j] + (col[j] - b[j]) * a for j in range(3)]
                    px[y][x] = min(allow, key=lambda i: sum((pal[3 * i + j] - c[j]) ** 2 for j in range(3)))
        elif k == 'map':
            # recolour: {from: [..], to: idx} within rect
            x0, y0, x1, y1 = R(o['rect'], px)
            fr = set(o['from'])
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if px[y][x] in fr:
                        px[y][x] = o['to']
        else:
            raise ValueError(k)
    return px, pal


def save(name, px, pal, d=None):
    from PIL import Image
    d = d or EN
    os.makedirs(d, exist_ok=True)
    im = Image.new('P', (len(px[0]), len(px)))
    im.putdata([v for r in px for v in r])
    im.putpalette(pal)
    im.save(os.path.join(d, name + '.png'))


def dirs(spec):
    """Spec "dir": "obj" -> raw OBJ sprites (work/gfx/ja/obj -> gfx/en/obj); default MBM."""
    if spec.get('dir') in ('obj', 'font4'):  # font4: 4bpp MFM glyph strips (tools/gfx/font4.py)
        d = spec['dir']
        return os.path.join(ROOT, 'work', 'gfx', 'ja', d), os.path.join(ROOT, 'gfx', 'en', d)
    return JA, EN


def main():
    a = sys.argv[1:]
    only = None
    if '--only' in a:
        i = a.index('--only'); only = a[i + 1]; del a[i:i + 2]
    sheet = None
    if '--sheet' in a:
        i = a.index('--sheet'); sheet = a[i + 1]; del a[i:i + 2]
    done = []
    for f in a:
        for spec in json.load(open(f, encoding='utf-8')):
            if only and only not in spec['name']:
                continue
            px, pal = apply(spec)
            save(spec['name'], px, pal, dirs(spec)[1])
            done.append(spec['name'])
    print('drew', len(done))
    if sheet:
        compare(done, sheet)


def compare(names, out, zoom=2):
    from PIL import Image
    ims = []
    for n in names:
        a = Image.open(os.path.join(JA, n + '.png')).convert('RGB')
        b = Image.open(os.path.join(EN, n + '.png')).convert('RGB')
        ims.append((a, b))
    W = max(a.width for a, _ in ims) * 2 * zoom + 12
    H = sum(a.height * zoom + 4 for a, _ in ims)
    S = Image.new('RGB', (W, H), (255, 0, 255))
    y = 0
    for a, b in ims:
        S.paste(a.resize((a.width * zoom, a.height * zoom), Image.NEAREST), (0, y))
        S.paste(b.resize((b.width * zoom, b.height * zoom), Image.NEAREST), (a.width * zoom + 8, y))
        y += a.height * zoom + 4
    S.save(out)


if __name__ == '__main__':
    main()
