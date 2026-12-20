#!/usr/bin/env python3
"""Money amounts in English: full yen with commas instead of 万/億 (tools/asm/money.asm).

build.py calls apply(rom). Sites (docs/re/engine.md "Numbers"):
  0x0800B3FC(dst, v)       results bonus list "%d万" / "%d億%d万" / "%d億"  -> "3,000,000"
  0x080093A0..0x080093F1   profile card money "%2d億%04d万" / "%4d万"      -> "3,000,000 yen"
  0x080524A4..0x080524E5   ranking (mode 3) "%d億" + "%d万" (then "%10s点")  -> "3,000,000"
  0x08090500               mission goal "%d万円稼げ！"                      -> GOAL_ONCE
  0x080900F4, 0x080902F8   mission goal "1日に%d万円を、%d回稼げ！"         -> GOAL_TIMES
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
HOOK = 0xFC1900            # build.py keeps 0xFC1900..0xFC1B00 out of the text arena
ONCE_AT = 0xFC1AA0
TIMES_AT = 0xFC1AC0
SUFFIX_AT = 0xFC1AF0
HOOK_END = 0xFC1B00
VENEER = 0x1457E4          # old banner formats (unused since tools/banner.py), in BL range

GOAL_ONCE = "Earn %s yen!"
GOAL_TIMES = "Earn %s yen a day, %d times!"
YEN = " yen"

ORIG = {
    0x00B3FC: "f0b54746 80b4071c",
    0x0093A0: "2a680b4f ba4217dd",
    0x0524A4: "13488542 12dd134c",
    0x090500: "30b50c1c 064d4069",
    0x0900F4: "70b5041c 0d1c074e",
    0x0902F8: "70b5041c 0d1c074e",
    VENEER: "25632563 25630000",
}


def assemble(base: int) -> bytes:
    arm = shutil.which("armips")
    if not arm:
        raise SystemExit("armips not found (needed for tools/asm/money.asm)")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "mn.bin"
        r = subprocess.run([arm, str(ROOT / "tools/asm/money.asm"), "-strequ", "OUTFILE", str(out),
                            "-equ", "BASE", hex(ROM_BASE + base),
                            "-equ", "s_goal_once", hex(ROM_BASE + ONCE_AT),
                            "-equ", "s_goal_times", hex(ROM_BASE + TIMES_AT)],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("money.asm: " + r.stdout + r.stderr)
        return out.read_bytes()


def bl(at: int, target: int) -> bytes:
    off = (target - (at + 4)) >> 1
    assert -(1 << 21) <= off < (1 << 21), "BL out of range"
    return struct.pack("<HH", 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))


def b(at: int, target: int) -> bytes:
    off = (target - (at + 4)) >> 1
    assert -1024 <= off < 1024
    return struct.pack("<H", 0xE000 | (off & 0x7FF))


def jump(r: int, target: int) -> bytes:
    """ldr rN,[pc,#0]; bx rN; .word target (entry must be word aligned)."""
    return struct.pack("<HHI", 0x4800 | (r << 8), 0x4700 | (r << 3), target)


def apply(rom: bytearray) -> str:
    for at, hx in ORIG.items():
        if rom[at:at + 8] != bytes.fromhex(hx.replace(" ", "")):
            raise SystemExit(f"money: code at {at:#x} is not the original")
    if any(rom[HOOK:HOOK_END]):
        raise SystemExit("money hook area not free")
    code = assemble(HOOK)
    assert HOOK + len(code) <= ONCE_AT, f"money code {len(code)} bytes overflows its slot"
    rom[HOOK:HOOK + len(code)] = code
    for at, s, end in ((ONCE_AT, GOAL_ONCE, TIMES_AT), (TIMES_AT, GOAL_TIMES, SUFFIX_AT),
                       (SUFFIX_AT, YEN, HOOK_END)):
        raw = s.encode("ascii") + b"\0"
        assert at + len(raw) <= end, f"money string {s!r} too long"
        rom[at:at + len(raw)] = raw
    yen10k, fmt10k, goal_once, goal_times = struct.unpack_from("<4I", code, 0)
    # veneer (Thumb -> ARM, r12 is scratch): bx pc; nop; ldr ip,[pc,#0]; bx ip; .word yen10k
    rom[VENEER:VENEER + 16] = struct.pack("<HHIII", 0x4778, 0x46C0, 0xE59FC000, 0xE12FFF1C, yen10k)
    # entries (args r0, r1; r2 free)
    rom[0x00B3FC:0x00B3FC + 8] = jump(2, fmt10k)
    rom[0x090500:0x090500 + 8] = jump(2, goal_once)
    rom[0x0900F4:0x0900F4 + 8] = jump(2, goal_times)
    rom[0x0902F8:0x0902F8 + 8] = jump(2, goal_times)
    # profile card: mov r0,sp; ldr r1,[r5]; ldr r2,[pc,#0x2c] (-> literal 0x93D4, only used by
    # the replaced code; 0x93CC is still read at 0x935E); bl veneer; b 0x93F2
    s = 0x0093A0
    code2 = struct.pack("<HHH", 0x4668, 0x6829, 0x4A0B) + bl(s + 6, VENEER) + b(s + 10, 0x0093F2)
    rom[s:s + len(code2)] = code2
    struct.pack_into("<I", rom, 0x0093D4, ROM_BASE + SUFFIX_AT)
    # ranking: adds r0,r6,#0; adds r1,r5,#0; movs r2,#0; bl veneer; b 0x524E6
    s = 0x0524A4
    code3 = struct.pack("<HHH", 0x1C30, 0x1C29, 0x2200) + bl(s + 6, VENEER) + b(s + 10, 0x0524E6)
    rom[s:s + len(code3)] = code3
    # results bonus list rows (0x0800B66A / 0x0800B690): "%-12s  %6s" / "%-8s  %10s" left the
    # 10-character English value past the right edge of the panel (22 cells fit); labels are at
    # most 12 except "Bankrupt Loss" (13, its value is never 10 characters wide)
    for at, orig in ((0x095A54, b"%-12s  %6s\0"), (0x095A60, b"%-8s  %10s\0")):
        if rom[at:at + len(orig)] != orig:
            raise SystemExit(f"money: bonus row format at {at:#x} is not the original")
        rom[at:at + len(orig)] = b"%-12s%10s\0".ljust(len(orig), b"\0")
    return f"money: full yen with commas at 6 sites, {len(code)} bytes at {HOOK:#x}"
