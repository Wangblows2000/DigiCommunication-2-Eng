#!/usr/bin/env python3
"""Latin name entry (docs/re/nameentry.md).

- Grid table 0x15BEDC (96 cells: s16 x, s16 y, u16 SJIS code, u16 0) gets full-width Latin, digits
  and punctuation, so the grid's own 8x8 font (MFM 0xDD6808) can draw them.
- That font is copied to NAME_FONT and extended with the glyphs it lacks (drawn from the game's
  h5x10 ASCII glyphs); codes stay sorted (binary search).
- tools/asm/nameentry.asm (armips) replaces "add character" 0x080500C4 and "delete character"
  0x08050118: Latin/digits/ASCII punctuation are stored as one half-width byte, so the name is
  drawn by the 6x12 VWF font in dialogue ($0) and on the profile card.

usage: python3 tools/nameentry.py ROM_IN ROM_OUT   (build.py calls apply(rom))
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
GRID = 0x15BEDC
K8 = 0xDD6808
H5X10 = 0xDD514C
ADD_FN = 0x0500C4
DEL_FN = 0x050118
NAME_HOOK = 0xFC0100      # code + table (< 0x200 bytes)
NAME_FONT = 0xFC0400      # relocated k8 glyph array (< 0xC00 bytes)
KANA_TBL = 0xFC1000      # original kana grid (katakana), shown in the toggled mode
NAME_END = 0xFC1400       # build.py's text arena starts here
CUR_SITE = 0x04FD68       # cursor_char, toggled-mode branch (was hiragana -> katakana)
DRAW_SITE = 0x04FDCE      # grid draw, toggled-mode branch

# rows y = 0..4, 6..10; columns x = 0..4 | 7..11 (y = 8 only has x = 0, 2, 4, 7, 9, 11)
LAYOUT = {
    0: "ABCDE" + "abcde",
    1: "FGHIJ" + "fghij",
    2: "KLMNO" + "klmno",
    3: "PQRST" + "pqrst",
    4: "UVWXY" + "uvwxy",
    6: "Z.,'-" + "z!?&~",
    7: "():;+" + "/#@*=",
    8: "\"_♪" + "★・ー",
    9: "01234" + "56789",
    10: "　　　　　" + "　　　　　",  # spaces (the last row is all space: easy to reach)
}
HAND = {0x81F4: bytes([0x0C, 0x0A, 0x08, 0x08, 0x38, 0x78, 0x30, 0x00])}  # ♪
XS = [0, 1, 2, 3, 4, 7, 8, 9, 10, 11]
XS8 = [0, 2, 4, 7, 9, 11]


def fullwidth(ch: str) -> int:
    if ch == " ":
        ch = "　"
    elif "!" <= ch <= "~":
        ch = {"'": "’", '"': "”", "-": "－", "~": "～"}.get(ch, chr(ord(ch) + 0xFEE0))
    b = ch.encode("cp932")
    assert len(b) == 2, ch
    return b[0] << 8 | b[1]


def grid_cells():
    cells = []
    for y, s in LAYOUT.items():
        xs = XS8 if y == 8 else XS
        assert len(s) == len(xs), (y, s)
        cells += [(x, y, fullwidth(c)) for x, c in zip(xs, s)]
    assert len(cells) == 96
    return cells


def _font(rom, h):
    w, hh = rom[h + 5], rom[h + 6]
    n, es = struct.unpack_from("<HH", rom, h + 8)
    p = struct.unpack_from("<I", rom, h + 16)[0] - ROM_BASE
    return w, hh, n, es, p


def _glyph8(rom, code: int) -> bytes:
    """8x8 rows (MSB = left) for an ASCII code, from the h5x10 font."""
    if code == 0x20:
        return bytes(8)
    w, hh, n, es, p = _font(rom, H5X10)
    i = code - 0x20
    assert struct.unpack_from(">H", rom, p + i * es)[0] == code
    rows = list(rom[p + i * es + 2:p + i * es + 2 + hh])
    ink = [y for y, v in enumerate(rows) if v]
    top, bot = ink[0], ink[-1]
    body = rows[top:bot + 1]
    while len(body) > 8:  # drop an interior blank row (j), else the bottom row
        blank = [k for k in range(1, len(body) - 1) if not body[k]]
        body.pop(blank[0] if blank else -1)
    at = max(0, min(top - 1, 8 - len(body)))  # caps on rows 0..6 like the stock glyphs
    out = [0] * 8
    for k, v in enumerate(body):
        out[at + k] = (v >> 2) & 0xFF  # 5 px wide -> columns 2..6
    return bytes(out)


def _ascii_of(code: int) -> int:
    b = bytes([code >> 8, code & 0xFF]).decode("cp932")
    m = {"　": " ", "’": "'", "”": '"', "－": "-", "～": "~"}
    if b in m:
        return ord(m[b])
    o = ord(b) - 0xFEE0
    return o if 0x21 <= o <= 0x7E else -1


def assemble(base: int) -> bytes:
    arm = shutil.which("armips")
    if not arm:
        raise SystemExit("armips not found (needed for tools/asm/nameentry.asm)")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "ne.bin"
        subprocess.run([arm, str(ROOT / "tools/asm/nameentry.asm"), "-strequ", "OUTFILE", str(out),
                        "-equ", "BASE", hex(ROM_BASE + base)], check=True, capture_output=True)
        return out.read_bytes()


def _katakana(c: int) -> int:
    # the game's own toggle rule (0x0804FD6A): 0x829F..0x82DD +0xA1, 0x82DE..0x82F1 +0xA2
    if 0x829F <= c <= 0x82DD:
        return c + 0xA1
    if 0x82DE <= c <= 0x82F1:
        return c + 0xA2
    return c


def apply(rom: bytearray) -> str:
    # 0. mode toggle: default mode = Latin grid; toggled mode = the original grid in katakana,
    #    read from a copy (the hiragana->katakana conversion at both sites is replaced by a
    #    lookup in KANA_TBL, same cell order).
    if rom[CUR_SITE:CUR_SITE + 2] == b"\x0a\x1c":  # adds r2, r1, #0 (unpatched)
        kana = bytearray()
        for i in range(96):
            x, y, c, p = struct.unpack_from("<hhHH", rom, GRID + 8 * i)
            kana += struct.pack("<hhHH", x, y, _katakana(c), p)
        kana += bytes(8)  # read when the cursor is off the grid
        rom[KANA_TBL:KANA_TBL + len(kana)] = kana
        th = lambda *h: struct.pack(f"<{len(h)}H", *h)
        rom[CUR_SITE:CUR_SITE + 12] = th(0x4A01, 0x189B, 0x8899, 0xE01A) + struct.pack(
            "<I", (KANA_TBL - GRID) & 0xFFFFFFFF)
        rom[DRAW_SITE:DRAW_SITE + 14] = th(0x00F8, 0x4901, 0x1840, 0x8885, 0xE018) + struct.pack(
            "<I", ROM_BASE + KANA_TBL)
    # 1. grid
    for i, (x, y, c) in enumerate(grid_cells()):
        struct.pack_into("<hhHH", rom, GRID + 8 * i, x, y, c, 0)
    # 2. font: copy + add missing glyphs, sorted
    w, hh, n, es, p = _font(rom, K8)
    have = {}
    for i in range(n):
        e = bytes(rom[p + i * es:p + (i + 1) * es])
        have[struct.unpack_from(">H", e)[0]] = e
    added = 0
    for x, y, c in grid_cells():
        if c in have:
            continue
        if c in HAND:
            have[c] = struct.pack(">H", c) + HAND[c]
        else:
            a = _ascii_of(c)
            assert a >= 0 or c == 0x8140, hex(c)
            have[c] = struct.pack(">H", c) + _glyph8(rom, 0x20 if c == 0x8140 else a)
        added += 1
    arr = b"".join(have[k] for k in sorted(have))
    assert NAME_FONT + len(arr) <= NAME_END, "name font overflows its slot"
    rom[NAME_FONT:NAME_FONT + len(arr)] = arr
    struct.pack_into("<H", rom, K8 + 8, len(have))
    struct.pack_into("<I", rom, K8 + 16, ROM_BASE + NAME_FONT)
    # 3. code
    code = assemble(NAME_HOOK)
    assert NAME_HOOK + len(code) <= NAME_FONT, "name hook overflows its slot"
    rom[NAME_HOOK:NAME_HOOK + len(code)] = code
    add_at, del_at = ROM_BASE + NAME_HOOK, ROM_BASE + NAME_HOOK + code_offset_of_back(code)
    assert rom[ADD_FN:ADD_FN + 2] == b"\x30\xb5" or rom[ADD_FN:ADD_FN + 4] == b"\x00\x4b\x18\x47"
    tramp = lambda t: struct.pack("<HHI", 0x4B00, 0x4718, t | 1)  # ldr r3,[pc]; bx r3; .word
    rom[ADD_FN:ADD_FN + 8] = tramp(add_at)
    rom[DEL_FN:DEL_FN + 8] = tramp(del_at)
    return f"name entry: Latin grid, k8 font +{added} glyphs at {NAME_FONT:#x}, hook {len(code)} bytes"


def code_offset_of_back(code: bytes) -> int:
    # 'back' starts right after input's final "pop {r0}; bx r0" (0xBC01, 0x4700)
    i = code.find(b"\x01\xbc\x00\x47")
    assert i > 0
    return i + 4


if __name__ == "__main__":
    src, dst = sys.argv[1:3]
    rom = bytearray(Path(src).read_bytes())
    print(apply(rom))
    Path(dst).write_bytes(rom)
