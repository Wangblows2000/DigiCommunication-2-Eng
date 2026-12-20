"""Smooth lettering helpers for large art (logos, signs): draw at S x resolution, scale down
bilinearly, blend over the picture and quantize to its palette. Also a diffusion inpaint to rebuild
flat/gradient backgrounds under erased lettering.
Used by tools/gfx/logo.py (title logo 0xB36C60, small logo 0x09CDE4) and signs2.py."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
JA = os.path.join(ROOT, 'work', 'gfx', 'ja', 'mbm')
EN = os.path.join(ROOT, 'gfx', 'en', 'mbm')
FONTS = os.path.join(ROOT, 'gfx', 'fonts')


def load(name, d=JA):
    im = Image.open(os.path.join(d, name + '.png'))
    idx = np.array(im, dtype=np.int32)
    pal = np.array(im.getpalette()[:768], dtype=np.float64).reshape(-1, 3)
    return idx, pal


def save(name, idx, pal, d=EN):
    im = Image.fromarray(idx.astype(np.uint8), 'P')
    im.putpalette([int(v) for v in pal.reshape(-1)])
    im.save(os.path.join(d, name + '.png'))


def font(f, size):
    return ImageFont.truetype(os.path.join(FONTS, f), max(1, int(round(size))))


def inpaint(rgb, known, fill, iters=600):
    """Rebuild rgb[fill] smoothly from rgb[known] (harmonic fill: repeated 4-neighbour averaging)."""
    out = rgb.copy()
    m = known | fill
    # start from the mean of known pixels
    if known.any():
        out[fill] = rgb[known].mean(axis=0)
    for _ in range(iters):
        acc = np.zeros_like(out)
        cnt = np.zeros(out.shape[:2])
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(out, dy, 0), dx, 1)
            sm = np.roll(np.roll(m, dy, 0), dx, 1)
            acc += sh * sm[..., None]
            cnt += sm
        upd = fill & (cnt > 0)
        out[upd] = acc[upd] / cnt[upd][:, None]
    return out


def nearest_fill(rgb, known, fill, smooth=0):
    """Fill rgb[fill] with the colour of the nearest known pixel (flat regions with sharp borders,
    no muddy blends between differently coloured shapes); optional light harmonic smoothing."""
    out = rgb.copy()
    have = known.copy()
    todo = fill & ~known
    nb = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
    while todo.any():
        acc = np.zeros_like(out)
        cnt = np.zeros(out.shape[:2])
        for dy, dx in nb:
            sh = np.roll(np.roll(out, dy, 0), dx, 1)
            sm_ = np.roll(np.roll(have, dy, 0), dx, 1)
            acc += sh * sm_[..., None]
            cnt += sm_
        upd = todo & (cnt > 0)
        if not upd.any():
            break
        # majority-ish: average of known neighbours, then snapped later by quantize
        out[upd] = acc[upd] / cnt[upd][:, None]
        have |= upd
        todo &= ~upd
    if smooth:
        out = inpaint(out, ~fill & (known | fill), fill, smooth)
    return out


def inpaint_rows(rgb, known, fill):
    """Fill rgb[fill] by linear interpolation along each row between the nearest known pixels
    (keeps horizontal structure such as music staff lines or stripes)."""
    out = rgb.copy()
    for y in range(rgb.shape[0]):
        ks = np.nonzero(known[y])[0]
        fs = np.nonzero(fill[y])[0]
        if len(ks) == 0 or len(fs) == 0:
            continue
        for c in range(3):
            out[y, fs, c] = np.interp(fs, ks, rgb[y, ks, c])
    return out


def dilate(m, r=1):
    o = m.copy()
    for _ in range(r):
        p = o.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            p |= np.roll(np.roll(o, dy, 0), dx, 1)
        o = p
    return o


def quantize(rgb, pal, allow):
    """Nearest palette index (from allow) per pixel; rgb HxWx3 float."""
    allow = np.array(sorted(allow))
    P = pal[allow]
    d = ((rgb[..., None, :] - P[None, None]) ** 2).sum(-1)
    return allow[d.argmin(-1)]


def downscale(canvas, w, h):
    """Hi-res RGBA canvas -> (rgb float HxWx3, alpha 0..1 HxW), bilinear (premultiplied by PIL)."""
    sm = canvas.resize((w, h), Image.BILINEAR)
    a = np.array(sm, dtype=np.float64)
    return a[..., :3], a[..., 3] / 255.0


def compose(idx, pal, rgb_bg, layer_rgb, layer_a, allow, region=None, thr=0.08, solid=0.5):
    """Blend a downscaled layer over the picture; where the picture is transparent (index 0) the
    layer is drawn unblended when alpha >= solid. Returns new index array."""
    out = idx.copy()
    a = layer_a.copy()
    if region is not None:
        a[~region] = 0
    opaque = idx != 0
    blend = rgb_bg * (1 - a[..., None]) + layer_rgb * a[..., None]
    q = quantize(blend, pal, allow)
    m1 = opaque & (a >= thr)
    out[m1] = q[m1]
    m2 = (~opaque) & (a >= solid)
    q2 = quantize(layer_rgb, pal, allow)
    out[m2] = q2[m2]
    return out


def glyph(ch, f, layers, S, angle=0.0, sx=1.0):
    """One glyph as RGBA at hi-res: layers = [(stroke_px_hi, rgb_or_fn, (dx, dy)_hi)] back to front.
    rgb_or_fn may be a callable(mask_bbox_h) -> per-row colours (gradient). Returns (img, ox, oy):
    img placed so that the glyph's origin (text anchor 'ls' = left baseline) is at (ox, oy)."""
    pad = max(l[0] for l in layers) + 8 * S
    l, t, r, b = f.getbbox(ch, anchor='ls')
    W, H = r - l + 2 * pad, b - t + 2 * pad
    ox, oy = pad - l, pad - t
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for sw, col, (dx, dy) in layers:
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).text((ox + dx, oy + dy), ch, font=f, anchor='ls', fill=255, stroke_width=sw, stroke_fill=255)
        if col is None:  # hollow: cut the mask out of the layers below (picture shows through)
            a = np.array(img.getchannel('A'), dtype=np.float64) * (1 - np.array(m, dtype=np.float64) / 255)
            img.putalpha(Image.fromarray(a.astype(np.uint8), 'L'))
            continue
        if callable(col):
            bb = m.getbbox() or (0, 0, W, H)
            g = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            arr = np.zeros((H, W, 4), dtype=np.uint8)
            for y in range(H):
                c = col((y - bb[1]) / max(1, bb[3] - bb[1] - 1))
                arr[y, :, :3] = c
            arr[..., 3] = 255
            g = Image.fromarray(arr, 'RGBA')
        else:
            g = Image.new('RGBA', (W, H), tuple(int(v) for v in col) + (255,))
        g.putalpha(m)
        img.alpha_composite(g)
    if angle:
        cx, cy = ox + (r - l) / 2, oy - (b - t) / 2
        img = img.rotate(angle, Image.BICUBIC, center=(cx, cy))
    if sx != 1.0:
        img = img.resize((max(1, int(img.width * sx)), img.height), Image.LANCZOS)
        ox = ox * sx
    return img, ox, oy


def lerp(stops, t):
    """stops [(t, (r,g,b))..] sorted; linear colour at t."""
    t = min(max(t, stops[0][0]), stops[-1][0])
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            u = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            return tuple(c0[i] + (c1[i] - c0[i]) * u for i in range(3))
    return stops[-1][1]


def tile_mask(idx):
    """Pixels inside 8x8 tiles that hold any non-zero pixel (drawing elsewhere costs new tiles)."""
    h, w = idx.shape
    t = (idx.reshape(h // 8, 8, w // 8, 8) != 0).any(axis=(1, 3))
    return np.repeat(np.repeat(t, 8, 0), 8, 1)
