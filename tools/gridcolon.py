#!/usr/bin/env python3
"""Text grid set-string 0x08071310 rewritten in place: a space after ':' is skipped, so fixed
6-px cell grids (card window title "Helper: Gema") show one gap, not two (tools/asm/gridcolon.asm;
docs/re/boxes.md "Card window title"). build.py calls apply(rom).
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
SITE = 0x071310
SIZE = 0x36                   # 0x08071310..0x08071346 (next function at 0x08071348)
ORIG = bytes.fromhex("00b50b1c0121c1831a22815e426a03e010700133013201390029"
                     "0ad018780028f6d1002905d02020107001320139" "0029fad101bc0047")


def apply(rom: bytearray) -> str:
    if rom[SITE:SITE + len(ORIG)] != ORIG:
        raise SystemExit(f"gridcolon: site {SITE:#x} is not the original bytes")
    arm = shutil.which("armips")
    if not arm:
        raise SystemExit("armips not found (needed for tools/asm/gridcolon.asm)")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "g.bin"
        r = subprocess.run([arm, str(ROOT / "tools/asm/gridcolon.asm"), "-strequ", "OUTFILE", str(out),
                            "-equ", "BASE", hex(ROM_BASE + SITE)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("armips gridcolon.asm:\n" + r.stdout + r.stderr)
        code = out.read_bytes()
    if len(code) > SIZE:
        raise SystemExit(f"gridcolon: {len(code)} bytes > {SIZE}")
    rom[SITE:SITE + SIZE] = code.ljust(SIZE, b"\x00")
    return f"gridcolon: ': ' -> ':' in text grids, {len(code)} bytes at {SITE:#x}"
