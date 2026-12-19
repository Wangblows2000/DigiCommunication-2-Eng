#!/usr/bin/env python3
"""Debug warp: make a script-table slot run another script record (test ROMs only).

  python3 tools/qa/swapdsc.py IN.gba OUT.gba SLOT_REC TARGET_REC
e.g. swapdsc.py build/nyo_en.gba build/test_tut.gba 0xd303fc 0xd31d54
     -> the opening (0xd303fc, table 0xAB1E14) runs the tutorial record 0xd31d54 instead.
Finds the DSC of both records in the ORIGINAL ROM, the table word pointing at SLOT's DSC in IN,
and rewrites it to TARGET's DSC as placed in IN (DSCs never move; only their MCM pointer does).
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import script  # noqa: E402

ORIG = ROOT / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"


def main():
    src, dst, slot, target = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16)
    d = script.find_dsc(ORIG.read_bytes())
    rom = bytearray(Path(src).read_bytes())
    want = struct.pack("<I", 0x08000000 + d[slot][0])
    hits = [i for i in range(0, 0x1000000, 4) if rom[i:i + 4] == want]
    if not hits:
        raise SystemExit("slot pointer not found")
    for h in hits:
        struct.pack_into("<I", rom, h, 0x08000000 + d[target][0])
        print(f"{h:#x}: DSC {d[slot][0]:#x} -> {d[target][0]:#x}")
    Path(dst).write_bytes(rom)


if __name__ == "__main__":
    main()
