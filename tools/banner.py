#!/usr/bin/env python3
"""Big banner text in English (tools/asm/banner.asm, docs/re/graphics-banner.md).

build.py calls apply(rom). The banner sheet MBM 0xD7CBC4 (448x32 = 56 tile columns x 4 rows)
is drawn tile-column by tile-column: GLYPHS maps each ASCII character to (first column, width
in columns). Digits keep the original 16x32 cells (columns 0..19); letters and punctuation are
one column (8x32) each in columns 20..; the graphics agent draws them there (tools/gfx).
`python3 tools/banner.py` prints the layout.
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
HOOK = 0xFC1500            # code (build.py keeps 0xFC1500..0xFC1900 out of the text arena)
TABLE = 0xFC1800           # 96 x (column, width) for 0x20..0x7F
UNIT_AT = 0xFC18C0         # unit strings
HOOK_END = 0xFC1900

COMPOSE = 0x02402C         # draw one line (obj, pos, str)
COMPOSE_ORIG = bytes.fromhex("f0b557464e464546e0b48fb0")
TEXT = 0x040144            # build both lines (obj, idx, &l1, &l2)
TEXT_ORIG = bytes.fromhex("f0b582b0041c0e1c71010d48")

COLS = 56
BLANK = 0xFF


def glyphs() -> dict[str, tuple[int, int]]:
    g = {str(d): (2 * d, 2) for d in range(10)}
    for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
        g[c] = (20 + i, 1)
    for i, c in enumerate(",!-.?+"):
        g[c] = (46 + i, 1)
    g[" "] = (BLANK, 1)
    return g


GLYPHS = glyphs()

# Mission unit strings (getter literal -> text). "plural|line 2" or "singular^plural|line 2";
# line 1 = value with commas + part 1. Japanese: 円 (yen), 人 (people), 日 (days).
UNITS = {
    0x090660: " YEN|TO GO",                 # 0x145819 円
    0x0904D8: " YEN|TO GO",                 # 0x145829 円
    0x0902D4: " PERSON^ PEOPLE|TO GO",      # 0x145846 人
    0x08FED0: " PERSON^ PEOPLE|TO GO",      # 0x145863 人
    0x0900C8: " DAY^ DAYS|TO GO",           # 0x145848 日
}
UNIT_ORIG = {0x090660: 0x145819, 0x0904D8: 0x145829, 0x0902D4: 0x145846, 0x08FED0: 0x145863,
             0x0900C8: 0x145848}


def table() -> bytes:
    t = bytearray()
    for c in range(0x20, 0x80):
        col, w = GLYPHS.get(chr(c), (BLANK, 0))
        t += bytes([col, w])
    return bytes(t)


def assemble(base: int) -> bytes:
    arm = shutil.which("armips")
    if not arm:
        raise SystemExit("armips not found (needed for tools/asm/banner.asm)")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "bn.bin"
        r = subprocess.run([arm, str(ROOT / "tools/asm/banner.asm"), "-strequ", "OUTFILE", str(out),
                            "-equ", "BASE", hex(ROM_BASE + base), "-equ", "TABLE", hex(ROM_BASE + TABLE)],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("banner.asm: " + r.stdout + r.stderr)
        return out.read_bytes()


def apply(rom: bytearray) -> str:
    if rom[COMPOSE:COMPOSE + 12] != COMPOSE_ORIG or rom[TEXT:TEXT + 12] != TEXT_ORIG:
        raise SystemExit("banner: composer code is not the original")
    if any(rom[HOOK:HOOK_END]):
        raise SystemExit("banner hook area not free")
    code = assemble(HOOK)
    assert HOOK + len(code) <= TABLE, f"banner code {len(code)} bytes overflows its slot"
    rom[HOOK:HOOK + len(code)] = code
    rom[TABLE:TABLE + 192] = table()
    at = UNIT_AT
    placed = {}
    for lit, text in UNITS.items():
        old = struct.unpack_from("<I", rom, lit)[0]
        assert old == ROM_BASE + UNIT_ORIG[lit], f"unit literal {lit:#x} = {old:#x}"
        if text not in placed:
            raw = text.encode("ascii") + b"\0"
            assert at + len(raw) <= HOOK_END, "banner unit strings overflow"
            rom[at:at + len(raw)] = raw
            placed[text] = at
            at += len(raw)
        struct.pack_into("<I", rom, lit, ROM_BASE + placed[text])
    compose_at, text_at = struct.unpack_from("<II", code, 0)   # entry words at the hook start
    # compose: ldr r3,[pc,#0]; bx r3; .word compose|1  (0x0802402C is word aligned)
    rom[COMPOSE:COMPOSE + 8] = struct.pack("<HHI", 0x4B00, 0x4718, compose_at)
    # text: push {r4}; ldr r4,[pc,#4]; bx r4; nop; .word text|1  (text pops r4 first)
    rom[TEXT:TEXT + 12] = struct.pack("<HHHHI", 0xB410, 0x4C01, 0x4720, 0x46C0, text_at)
    return f"banner: English big-banner composer, {len(code)} bytes at {HOOK:#x}, units {len(placed)}"


def main():
    used = sorted((c, w, ch) for ch, (c, w) in GLYPHS.items() if c != BLANK)
    print(f"sheet columns ({COLS} x 8 px, 32 px tall):")
    for c, w, ch in used:
        print(f"  col {c:2d}..{c + w - 1:2d}  x={c * 8:3d}..{(c + w) * 8 - 1:3d}  {ch!r}")


if __name__ == "__main__":
    main()
