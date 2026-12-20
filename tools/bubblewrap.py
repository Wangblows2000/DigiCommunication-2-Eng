#!/usr/bin/env python3
"""Word wrap in the dialogue renderer 0x08070EB0 (tools/asm/bubblewrap.asm). build.py calls apply(rom).

fit.py wraps dialogue for the 108-px story bubble, but some scenes open a smaller bubble (text
surface 84 px: "Just leave me a|lone," in the chapter 11 bed scene). The surface-width read after
the call at 0x08070F86 now goes through a hook that returns 0 (= break here) at a space whose next
word does not fit. Veneer: 8 bytes at 0x08040150, inside the old banner text builder 0x08040144
(dead: tools/banner.py turns its first 12 bytes into a jump to its own builder), Thumb
`ldr r3,[pc]; bx r3; .word hook|1`.
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
HOOK = 0xFC1E00            # build.py keeps 0xFC1E00..0xFC1F00 out of the text arena
HOOK_END = 0xFC1F00
SITE = 0x070F8A            # ldr r0,[sp,#8]; lsls r0,r0,#16; asrs r6,r0,#16
SITE_ORIG = bytes.fromhex("029800040614")
VENEER = 0x040150
VENEER_ORIG = bytes.fromhex("0d18156010300f18")


def assemble(base: int) -> bytes:
    arm = shutil.which("armips")
    if not arm:
        raise SystemExit("armips not found (needed for tools/asm/bubblewrap.asm)")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "bw.bin"
        r = subprocess.run([arm, str(ROOT / "tools/asm/bubblewrap.asm"), "-strequ", "OUTFILE", str(out),
                            "-equ", "BASE", hex(ROM_BASE + base)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("bubblewrap.asm: " + r.stdout + r.stderr)
        return out.read_bytes()


def apply(rom: bytearray) -> str:
    if rom[SITE:SITE + 6] != SITE_ORIG or rom[VENEER:VENEER + 8] != VENEER_ORIG:
        raise SystemExit("bubblewrap: site or veneer area is not the original")
    if any(rom[HOOK:HOOK_END]):
        raise SystemExit("bubblewrap hook area not free")
    code = assemble(HOOK)
    assert HOOK + len(code) <= HOOK_END
    rom[HOOK:HOOK + len(code)] = code
    rom[VENEER:VENEER + 8] = struct.pack("<HHI", 0x4B00, 0x4718, ROM_BASE + HOOK + 1)
    off = (VENEER - (SITE + 4)) >> 1
    rom[SITE:SITE + 6] = struct.pack("<HHH", 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF),
                                     0x46C0)
    return f"bubblewrap: dialogue renderer 0x08070EB0 breaks at spaces, {len(code)} bytes at {HOOK:#x}"
