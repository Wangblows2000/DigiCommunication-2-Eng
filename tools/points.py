#!/usr/bin/env python3
"""Results screen "Shop Points" value in English: "118.95M" instead of "1億1895万"
(tools/asm/points.asm; docs/re/engine.md "Numbers").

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
HOOK = 0xFC1D00              # build.py keeps 0xFC1D00..0xFC1E00 out of the text arena
HOOK_END = 0xFC1E00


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
    code = assemble(HOOK)
    assert HOOK + len(code) <= HOOK_END, "points hook overflows its slot"
    rom[HOOK:HOOK + len(code)] = code
    # 0xB9F2: ldr r0,[pc,#4]; bx r0; (pad); .word hook|1   (literal at 0xB9F8, word aligned)
    rom[SITE:SITE + 10] = struct.pack("<HHHI", 0x4801, 0x4700, 0x46C0, ROM_BASE + HOOK | 1)
    return f"points: shop points as M/B, {len(code)} bytes at {HOOK:#x}"
