#!/usr/bin/env python3
"""Card explanation window pager (deck edit, R on a card): pages split on 0x0C
(tools/asm/effpager.asm; docs/re/boxes.md "Card explanation window").

build.py calls apply(rom); tools/fit.py puts 0x0C ("\\f") between pages in context effect90.
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM_BASE = 0x08000000
COUNT = 0x039AE4             # count(card): TEXTs - 1
COUNT_ORIG = bytes.fromhex("00b50021ffF78AFF")
GET = 0x039AF8               # get(card, page)
GET_ORIG = bytes.fromhex("10b50c1c0021fff7")
SITE = 0x051AB2              # drawer loop end: ldrb r0,[r3]; cmp r0,#0
SITE_ORIG = bytes.fromhex("18780028")
STOP = 0x145804              # old banner format "%d%c" (dead since tools/banner.py), in BL range
STOP_ORIG = bytes.fromhex("2564256300000000")
HOOK = 0xFC1C20              # build.py keeps 0xFC1C20..0xFC1D00 out of the text arena
HOOK_END = 0xFC1D00


def assemble(base: int) -> bytes:
    arm = shutil.which("armips")
    if not arm:
        raise SystemExit("armips not found (needed for tools/asm/effpager.asm)")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "ep.bin"
        r = subprocess.run([arm, str(ROOT / "tools/asm/effpager.asm"), "-strequ", "OUTFILE", str(out),
                            "-equ", "BASE", hex(ROM_BASE + base)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("armips effpager.asm:\n" + r.stdout + r.stderr)
        return out.read_bytes()


def labels(base: int) -> dict[str, int]:
    """count is at the start, get follows it: find get by assembling with a symbol file."""
    arm = shutil.which("armips")
    with tempfile.TemporaryDirectory() as d:
        out, sym = Path(d) / "ep.bin", Path(d) / "ep.sym"
        subprocess.run([arm, str(ROOT / "tools/asm/effpager.asm"), "-strequ", "OUTFILE", str(out),
                        "-equ", "BASE", hex(ROM_BASE + base), "-sym", str(sym)], check=True,
                       capture_output=True)
        res = {}
        for line in sym.read_text().splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1] in ("count", "get"):
                res[parts[1]] = int(parts[0], 16)
        return res


def bl(at: int, to: int) -> bytes:
    off = (to - (at + 4)) >> 1
    return struct.pack("<HH", 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))


def apply(rom: bytearray) -> str:
    for at, orig, what in ((COUNT, COUNT_ORIG, "count"), (GET, GET_ORIG, "get"), (SITE, SITE_ORIG, "drawer"),
                           (STOP, STOP_ORIG, "stop slot")):
        if rom[at:at + len(orig)] != orig:
            raise SystemExit(f"effpager: {what} at {at:#x} is not the original bytes")
    if any(rom[HOOK:HOOK_END]):
        raise SystemExit("effpager hook area not free")
    code = assemble(HOOK)
    assert HOOK + len(code) <= HOOK_END, "effpager hook overflows its slot"
    rom[HOOK:HOOK + len(code)] = code
    lab = labels(HOOK)
    rom[COUNT:COUNT + 8] = struct.pack("<HHI", 0x4A00, 0x4710, lab["count"] | 1)
    rom[GET:GET + 8] = struct.pack("<HHI", 0x4A00, 0x4710, lab["get"] | 1)
    # stop: ldrb r0,[r3]; cmp r0,#0x0C; bne +0; mov r0,#0; cmp r0,#0; bx lr  (flags for the beq after)
    rom[STOP:STOP + 12] = struct.pack("<6H", 0x7818, 0x280C, 0xD100, 0x2000, 0x2800, 0x4770)
    rom[SITE:SITE + 4] = bl(ROM_BASE + SITE, ROM_BASE + STOP)
    return f"effpager: card explanation window pages on 0x0C, {len(code)} bytes at {HOOK:#x}"
