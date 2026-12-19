#!/usr/bin/env python3
"""Thumb/ARM disassembly of the ROM with literal-pool values resolved.
usage: dis.py START [COUNT=40] [--arm] [--rom FILE]"""
import argparse
import struct
from pathlib import Path

import capstone

ROM = Path(__file__).resolve().parent.parent / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("start")
    ap.add_argument("count", nargs="?", type=int, default=40)
    ap.add_argument("--arm", action="store_true")
    ap.add_argument("--rom", default=str(ROM))
    a = ap.parse_args()
    rom = Path(a.rom).read_bytes()
    st = int(a.start, 16) & 0x1FFFFFF
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM if a.arm else capstone.CS_MODE_THUMB)
    n = 0
    for ins in md.disasm(rom[st:st + a.count * 4 + 8], 0x08000000 + st):
        extra = ""
        if ins.mnemonic == "ldr" and "[pc" in ins.op_str:
            try:
                imm = int(ins.op_str.split("#")[-1].rstrip("]"), 0)
            except ValueError:
                imm = 0
            base = ((ins.address + (8 if a.arm else 4)) & ~3) + imm
            extra = f"   ; ={struct.unpack_from('<I', rom, base - 0x08000000)[0]:#x}"
        print(f"{ins.address:08x}: {ins.bytes.hex():10s} {ins.mnemonic} {ins.op_str}{extra}")
        n += 1
        if n >= a.count:
            break


if __name__ == "__main__":
    main()
