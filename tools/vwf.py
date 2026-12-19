#!/usr/bin/env python3
"""Variable-width font for the half-width 6x12 font (docs/re/fonts.md §VWF).

The text renderer already advances by the glyph width that the font's measure method returns
(MFM font class, method at 0x08069298: returns header w,h for every glyph) and wraps by pixels
(0x08070FC8: x + w + 12 > box width -> new line). The hook replaces that method: for the h6x12
header and codes 0x20..0x7E it returns a per-glyph width from WIDTHS; everything else unchanged.

  python3 tools/vwf.py            print the width table
  build.py calls apply(rom) and fit.py uses WIDTHS for pixel wrapping.
"""
from __future__ import annotations

import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
H6X12 = 0xDD58E0
MEASURE = 0x069298        # MFM measure(out, font, code) - 18 bytes, we write 8
HOOK = 0xFC0000           # hook code + width table (build.py keeps it out of the text arena)
HOOK_END = 0xFC0100
SPACE_W = 4
GAP = 1                   # blank columns per glyph (the leading column LEFT)
LEFT = 1                  # ink starts at column 1: the renderer drops column 0 (seen in game)


FIXED = set(range(0x30, 0x3A))  # digits keep 6 px (right-aligned number columns)


def _glyphs(rom):
    h = rom[H6X12 + 6]
    n, sz = struct.unpack_from("<HH", rom, H6X12 + 8)
    data = struct.unpack_from("<I", rom, H6X12 + 16)[0] - ROM_BASE
    bpr = (sz - 2) // h
    for i in range(n):
        p = data + i * sz
        code = struct.unpack_from(">H", rom, p)[0]
        if 0x20 <= code <= 0x7E:
            yield code, p + 2, h, bpr


def _cols(rom, p, h, bpr, w=6):
    cols = 0
    for y in range(h):
        cols |= int.from_bytes(rom[p + y * bpr:p + (y + 1) * bpr], "big")
    xs = [x for x in range(w) if cols & (1 << (bpr * 8 - 1 - x))]
    return (min(xs), max(xs)) if xs else (None, None)


def left_align(rom: bytearray):
    """Shift every proportional ASCII glyph of h6x12 so its ink starts at column LEFT."""
    for code, p, h, bpr in _glyphs(rom):
        if code in FIXED or code == 0x20:
            continue
        lo, _ = _cols(rom, p, h, bpr)
        if lo is None or lo == LEFT:
            continue
        for y in range(h):
            v = int.from_bytes(rom[p + y * bpr:p + (y + 1) * bpr], "big")
            v = v << (lo - LEFT) if lo > LEFT else v >> (LEFT - lo)
            rom[p + y * bpr:p + (y + 1) * bpr] = (v & ((1 << bpr * 8) - 1)).to_bytes(bpr, "big")


def ink_widths(rom: bytes) -> dict[int, int]:
    """Advance per code for the left-aligned font: ink width + GAP (digits 6, space SPACE_W)."""
    out = {}
    for code, p, h, bpr in _glyphs(rom):
        lo, hi = _cols(rom, p, h, bpr)
        if code == 0x20 or lo is None:
            out[code] = SPACE_W
        elif code in FIXED:
            out[code] = 6
        else:
            out[code] = min(6, hi - lo + 1 + GAP)
    return out


_W = None


def widths(rom: bytes | None = None) -> dict[int, int]:
    """Width per ASCII code (0x20..0x7E) of the patched font (cached)."""
    global _W
    if _W is None:
        if rom is None:
            import build  # noqa: F401  (circular-safe: only for ROM_PATH)
            rom = build.ROM_PATH.read_bytes()
            rom = bytearray(rom)
            build.patch_fonts(rom)
        rom = bytearray(rom)
        use_small_glyphs(rom)
        left_align(rom)
        _W = ink_widths(rom)
    return _W


def thumb(*hw: int) -> bytes:
    return struct.pack(f"<{len(hw)}H", *hw)


def hook_code(table_addr: int, table5_addr: int) -> bytes:
    # r0 = out (u16 w, u16 h), r1 = font object ([r1+8] = MFM header), r2 = code
    # h6x12 -> table, h5x10 -> table5 (advance = ink width + 1 px gap; the detail window's
    # draw loop 0x08051914 adds the text object's spacing [obj+0x18], which is 0 there)
    c = thumb(
        0xB510,  # 0  push {r4, lr}
        0x688B,  # 2  ldr r3, [r1, #8]
        0x799C,  # 4  ldrb r4, [r3, #6]
        0x8044,  # 6  strh r4, [r0, #2]
        0x795C,  # 8  ldrb r4, [r3, #5]
        0x1C11,  # 10 adds r1, r2, #0
        0x3920,  # 12 subs r1, #0x20
        0x295E,  # 14 cmp r1, #0x5e
        0xD809,  # 16 bhi store
        0x4A07,  # 18 ldr r2, =H6X12
        0x4293,  # 20 cmp r3, r2
        0xD101,  # 22 bne try2
        0x4B06,  # 24 ldr r3, =table
        0xE003,  # 26 b load
        0x4A06,  # 28 try2: ldr r2, =H5X10
        0x4293,  # 30 cmp r3, r2
        0xD101,  # 32 bne store
        0x4B06,  # 34 ldr r3, =table5
        0x5C5C,  # 36 load: ldrb r4, [r3, r1]
        0x8004,  # 38 store: strh r4, [r0]
        0xBC10,  # 40 pop {r4}
        0xBC02,  # 42 pop {r1}
        0x4708,  # 44 bx r1
        0x0000,  # 46 pad
    )
    assert len(c) == 48
    return c + struct.pack("<IIII", ROM_BASE + H6X12, table_addr, ROM_BASE + H5X10, table5_addr)


H5X10 = 0xDD514C
SPACE5_W = 3  # h5x10 space advance


def ink_widths5(rom: bytes) -> dict[int, int]:
    """h5x10 advance per code = ink width + GAP (digits keep 5, space SPACE5_W)."""
    out = {}
    for code, p, h, bpr in _glyphs_of(rom, H5X10):
        lo, hi = _cols(rom, p, h, bpr, w=5)
        if code == 0x20 or lo is None:
            out[code] = SPACE5_W
        elif code in FIXED:
            out[code] = 5
        else:
            out[code] = hi - lo + 1 + GAP
    return out


def align_h5x10(rom: bytearray):
    """Shift proportional h5x10 ASCII glyphs so their ink starts at column LEFT (the detail
    window's blitter drops column 0 too, seen in game: work/qa/engine4/c0z.png). Run after
    nameentry.apply (it copies h5x10 glyphs into its 8x8 grid font with their own bearing)."""
    for code, p, h, bpr in _glyphs_of(rom, H5X10):
        if code in FIXED or code == 0x20:
            continue
        lo, _ = _cols(rom, p, h, bpr, w=5)
        if lo is None or lo == LEFT:
            continue
        for y in range(h):
            v = rom[p + y]
            rom[p + y] = (v << (lo - LEFT)) & 0xFF if lo > LEFT else v >> (LEFT - lo)


_W5 = None


def widths5() -> dict[int, int]:
    """Advance per ASCII code in h5x10 windows."""
    global _W5
    if _W5 is None:
        import build
        rom = bytearray(build.ROM_PATH.read_bytes())
        build.patch_fonts(rom)
        _W5 = ink_widths5(rom)
    return _W5
Y_OFF = 1  # 10-row glyphs sit one row down in the 12-row cell (baseline match, measured in game)


def use_small_glyphs(rom: bytearray):
    """Replace h6x12 ASCII bitmaps (not digits) by the game's own h5x10 glyphs (4 px ink),
    one row down; left_align() then packs them."""
    small = {}
    for code, p, h, bpr in _glyphs_of(rom, H5X10):
        small[code] = [int.from_bytes(rom[p + y * bpr:p + (y + 1) * bpr], "big") << (8 * (2 - bpr))
                       for y in range(h)]
    for code, p, h, bpr in _glyphs(rom):
        if code in FIXED or code not in small or code in (0x7E,):
            continue
        rows = [0] * h
        for y, v in enumerate(small[code]):
            if y + Y_OFF < h:
                rows[y + Y_OFF] = v >> (8 * (2 - bpr))
        for y in range(h):
            rom[p + y * bpr:p + (y + 1) * bpr] = rows[y].to_bytes(bpr, "big")


def _glyphs_of(rom, hdr):
    global H6X12
    keep = H6X12
    H6X12 = hdr
    try:
        return list(_glyphs(rom))
    finally:
        H6X12 = keep


def apply(rom: bytearray) -> str:
    use_small_glyphs(rom)
    left_align(rom)
    w = ink_widths(rom)
    w5 = ink_widths5(rom)
    table = bytes(w.get(0x20 + i, 6) for i in range(0x5F))
    table5 = bytes(w5.get(0x20 + i, 5) for i in range(0x5F))
    code = hook_code(ROM_BASE + HOOK + 0x40, ROM_BASE + HOOK + 0xA0)
    if any(rom[HOOK:HOOK_END]):
        raise SystemExit("VWF hook area not free")
    assert len(code) <= 0x40
    rom[HOOK:HOOK + len(code)] = code
    rom[HOOK + 0x40:HOOK + 0x40 + len(table)] = table
    rom[HOOK + 0xA0:HOOK + 0xA0 + len(table5)] = table5
    # measure() -> ldr r3,[pc,#0]; bx r3; .word HOOK|1
    rom[MEASURE:MEASURE + 8] = thumb(0x4B00, 0x4718) + struct.pack("<I", ROM_BASE + HOOK + 1)
    return (f"VWF: h6x12 widths {min(w.values())}..{max(w.values())} px, "
            f"h5x10 {min(w5.values())}..{max(w5.values())} px, hook {HOOK:#x}")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    w = widths()
    print(" ".join(f"{chr(c)}{v}" for c, v in sorted(w.items())))
