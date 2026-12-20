#!/usr/bin/env python3
"""Word wrap in the bitmap text drawer 0x08051914 (tools/asm/wordwrap.asm). build.py calls apply(rom).

The drawer is the one for stage select ("Win Condition: %-s"), the card detail window and other
run-time strings; it broke lines mid-word ("Earn 3,000,|000 yen"). The surface-width call at
0x08051A16 now goes through a hook that returns 0 (= break here) at a space whose next word
does not fit. The dialogue renderer 0x08070EB0 is not hooked: dialogue is pre-wrapped by fit.py.
"""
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
SITE = 0x051A16            # bl 0x0806F6B4; cmp r4,r0; ble 0x08051A6A
SITE_ORIG = bytes.fromhex("1df04dfe844225dd")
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
    if rom[SITE:SITE + 8] != SITE_ORIG or rom[VENEER:VENEER + 8] != VENEER_ORIG:
        raise SystemExit("wordwrap: site or veneer area is not the original")
    if any(rom[HOOK:HOOK_END]):
        raise SystemExit("wordwrap hook area not free")
    code = assemble(HOOK)
    assert HOOK + len(code) <= HOOK_END
    rom[HOOK:HOOK + len(code)] = code
    # Thumb -> ARM veneer (r12 scratch): bx pc; nop; ldr ip,[pc,#0]; bx ip; .word hook|1
    rom[VENEER:VENEER + 16] = struct.pack("<HHIII", 0x4778, 0x46C0, 0xE59FC000, 0xE12FFF1C,
                                          ROM_BASE + HOOK + 1)
    off = (VENEER - (SITE + 4)) >> 1
    rom[SITE:SITE + 4] = struct.pack("<HH", 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))
    return f"wordwrap: drawer 0x08051914 breaks at spaces, {len(code)} bytes at {HOOK:#x}"
