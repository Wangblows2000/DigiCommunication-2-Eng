#!/usr/bin/env python3
"""Results screen "Shop Points" value in English: "118.95M" instead of "1億1895万", and the
Manager Ranking value "140M pts" (was "1億4000万点"; tools/asm/points.asm; docs/re/engine.md
"Numbers").

build.py calls apply(rom). Glyph codes 0x2C ',' 0x2E '.' 0x3C 'M' 0x3D 'B' of font g12x16
(MFM 0xD823EC) are drawn by the graphics side (docs/status.md "For graphics").
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
SITE = 0x00B9F2              # after the 999,999 cap: ldr r0,=0x270F; cmp r6,r0; bgt; ldr r1,=fmt
SITE_ORIG = bytes.fromhex("06488642" "0ddc0549")
RANK = 0x0524A4              # Manager Ranking value: r5 = value / 10,000, r6 = dst ("%d億"+"%d万")
RANK_ORIG = bytes.fromhex("13488542" "12dd134c")
HOOK = 0xFC1F00             # build.py keeps 0xFC1F00..0xFC2100 out of the text arena
HOOK_END = 0xFC2100


def assemble(base: int) -> bytes:
    arm = shutil.which("armips")
    if not arm:
        raise SystemExit("armips not found (needed for tools/asm/points.asm)")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "pt.bin"
        r = subprocess.run([arm, str(ROOT / "tools/asm/points.asm"), "-strequ", "OUTFILE", str(out),
                            "-equ", "BASE", hex(ROM_BASE + base)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("armips points.asm:\n" + r.stdout + r.stderr)
        return out.read_bytes()


def apply(rom: bytearray) -> str:
    if rom[SITE:SITE + len(SITE_ORIG)] != SITE_ORIG:
        raise SystemExit(f"points: site {SITE:#x} is not the original bytes")
    if any(rom[HOOK:HOOK_END]):
        raise SystemExit("points hook area not free")
    if rom[RANK:RANK + len(RANK_ORIG)] != RANK_ORIG:
        raise SystemExit(f"points: ranking site {RANK:#x} is not the original bytes")
    code = assemble(HOOK)
    assert HOOK + len(code) <= HOOK_END, "points hook overflows its slot"
    rom[HOOK:HOOK + len(code)] = code
    points, rank = struct.unpack_from("<2I", code, 0)
    # 0xB9F2: ldr r0,[pc,#4]; bx r0; (pad); .word hook|1   (literal at 0xB9F8, word aligned)
    rom[SITE:SITE + 10] = struct.pack("<HHHI", 0x4801, 0x4700, 0x46C0, points)
    # 0x524A4 (word aligned): ldr r0,[pc,#0]; bx r0; .word rank|1 (returns to 0x080524E6)
    rom[RANK:RANK + 8] = struct.pack("<HHI", 0x4800, 0x4700, rank)
    return f"points: shop points + ranking as millions, {len(code)} bytes at {HOOK:#x}"


G12 = 0xD823EC               # MFM g12x16: data pointer at +0x10, n at +8, cell size at +0xA
COPY = {0x3A: 0x2E, 0x3B: 0x3C}  # drawn code <- glyph slot ('.' as 万 0x3A, 'M' as 億 0x3B)


def glyphs(rom: bytearray) -> str:
    """After the graphics insert: copy the '.' and 'M' bitmaps into the 万/億 slots, the only
    non-digit codes the results grid draws in this font (tools/asm/points.asm)."""
    n, sz = struct.unpack_from("<HH", rom, G12 + 8)
    data = struct.unpack_from("<I", rom, G12 + 0x10)[0] - ROM_BASE
    slot = {struct.unpack_from(">H", rom, data + i * sz)[0]: data + i * sz for i in range(n)}
    blank = []
    for dst, src in COPY.items():
        if not any(rom[slot[src] + 2:slot[src] + sz]):
            blank.append(chr(src))
        rom[slot[dst] + 2:slot[dst] + sz] = rom[slot[src] + 2:slot[src] + sz]
    return "points: g12x16 '.'/'M' copied to 0x3A/0x3B" + (f" (blank: {''.join(blank)})" if blank else "")
