#!/usr/bin/env python3
"""Detail-window pager: long descriptions split on 0x0C into extra pages (tools/asm/pager.asm).

build.py calls apply(rom); fit.py puts 0x0C (written as "\\f" in fitted text) after every
`lines` lines in contexts with "pages": true (text/boxes.json detail20).
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
ADD_PAGE = 0x0414B0          # add_page(obj, str), first 8 bytes replaced
ORIG = bytes.fromhex("f0b5 4746 80b4 061c".replace(" ", ""))
HOOK = 0xFC1400              # build.py keeps 0xFC1400..0xFC1500 out of the text arena
HOOK_END = 0xFC1500


def assemble(base: int) -> bytes:
    arm = shutil.which("armips")
    if not arm:
        raise SystemExit("armips not found (needed for tools/asm/pager.asm)")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "pg.bin"
        subprocess.run([arm, str(ROOT / "tools/asm/pager.asm"), "-strequ", "OUTFILE", str(out),
                        "-equ", "BASE", hex(ROM_BASE + base)], check=True, capture_output=True)
        return out.read_bytes()


def apply(rom: bytearray) -> str:
    if rom[ADD_PAGE:ADD_PAGE + 8] != ORIG:
        raise SystemExit("pager: add_page 0x080414B0 is not the original code")
    if any(rom[HOOK:HOOK_END]):
        raise SystemExit("pager hook area not free")
    code = assemble(HOOK)
    assert HOOK + len(code) <= HOOK_END, "pager hook overflows its slot"
    rom[HOOK:HOOK + len(code)] = code
    # add_page: ldr r2, [pc, #0]; bx r2; .word wrap|1   (0x080414B0 is word aligned)
    rom[ADD_PAGE:ADD_PAGE + 8] = struct.pack("<HHI", 0x4A00, 0x4710, ROM_BASE + HOOK + 1)
    return f"pager: detail window splits pages on 0x0C, hook {len(code)} bytes at {HOOK:#x}"
