#!/usr/bin/env python3
"""Word wrap in the text renderer (tools/asm/wordwrap.asm). build.py calls apply(rom)."""
from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
HOOK = 0xFC1B00            # build.py keeps 0xFC1B00..0xFC1C00 out of the text arena
HOOK_END = 0xFC1C00
SITE = 0x070FC8            # cmp r0,r6; ble +2; movs r2,#1
SITE_ORIG = bytes.fromhex("b04200dd0122")
VENEER = 0x1457F4          # old banner format "%c%c%c%c" (unused since tools/banner.py)
VENEER_ORIG = bytes.fromhex("2563256325632563")


def assemble(base: int) -> bytes:
    arm = shutil.which("armips")
    if not arm:
        raise SystemExit("armips not found (needed for tools/asm/wordwrap.asm)")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "ww.bin"
        r = subprocess.run([arm, str(ROOT / "tools/asm/wordwrap.asm"), "-strequ", "OUTFILE", str(out),
                            "-equ", "BASE", hex(ROM_BASE + base)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("wordwrap.asm: " + r.stdout + r.stderr)
        return out.read_bytes()


def apply(rom: bytearray) -> str:
    if rom[SITE:SITE + 6] != SITE_ORIG or rom[VENEER:VENEER + 8] != VENEER_ORIG:
        raise SystemExit("wordwrap: site or veneer area is not the original")
    if any(rom[HOOK:HOOK_END]):
        raise SystemExit("wordwrap hook area not free")
    code = assemble(HOOK)
    assert HOOK + len(code) <= HOOK_END
    rom[HOOK:HOOK + len(code)] = code
    rom[VENEER:VENEER + 16] = struct.pack("<HHIII", 0x4778, 0x46C0, 0xE59FC000, 0xE12FFF1C,
                                          ROM_BASE + HOOK + 1)
    off = (VENEER - (SITE + 4)) >> 1
    bl = struct.pack("<HH", 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))
    rom[SITE:SITE + 6] = bl + struct.pack("<H", 0x1C02)   # bl wrap; adds r2,r0,#0
    return f"wordwrap: renderer breaks at spaces, {len(code)} bytes at {HOOK:#x}"
