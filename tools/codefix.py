#!/usr/bin/env python3
"""Small code patches for English text (docs/re/ui.md "Code fixes"). build.py calls apply(rom).

  0x080088D8  profile-card list: own card label copied with a fixed length 13 (自分のめいし + NUL);
              "My Profile Card" + NUL needs 16 (the heap block is 0x15 bytes)
  0x0801ECFC  Fukuwarai saved-data slot: 点 drawn as one SJIS glyph (code literal 0x935F at
              0x1EE44, x = 0x84 on a 144-px row); now the string "pt" through the row's own
              string drawer 0x0801EBCC (6 px per ASCII char, ends at x = 144)
  0x080279CA  default deck names: copies "０" (ui:0x11a69c, 3 bytes) and sets byte 1 = 0x50 + i
              (SJIS Ａ..Ｅ = 82 60..64); now byte 0 = 'A' + i, so "Deck %s" + "A\\0" -> "Deck A".."Deck E"
  0x08027D1A  default shop names: the same code for "Shop %s" (copies ui:0x11a7d0, now "A"); was
              "Shop 0P".."Shop 0T" (final16), now "Shop A".."Shop E"
"""
from __future__ import annotations

import struct

ROM_BASE = 0x08000000
STR_AT = 0xFC1C00          # build.py keeps 0xFC1C00..0xFC1C20 out of the text arena
STR_END = 0xFC1C20
PTS = "pt"

ORIG = {
    0x0088D8: "0d22",
    0x01ECFC: "0d9a10688468683400" "23e15e4018396b02ab84221a8000225a80029a4a4b646855f060fc",
    0x01EE44: "5f930000",
    0x0279CA: "50306870",
    0x027D1A: "50306870",
}


def bl(at: int, target: int) -> bytes:
    off = (target - (at + 4)) >> 1
    assert -(1 << 21) <= off < (1 << 21), "BL out of range"
    return struct.pack("<HH", 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))


def apply(rom: bytearray) -> str:
    for at, hx in ORIG.items():
        raw = bytes.fromhex(hx)
        if rom[at:at + len(raw)] != raw:
            raise SystemExit(f"codefix: code at {at:#x} is not the original")
    if any(rom[STR_AT:STR_END]):
        raise SystemExit("codefix string area not free")
    # profile-card list label copy length 13 -> 16
    rom[0x0088D8:0x0088DA] = struct.pack("<H", 0x2210)
    # Fukuwarai slot unit: add r3,sp,#8; movs r2,#0x84; strh r2,[r3]; movs r2,#0; strh r2,[r3,#2];
    # ldr r2,[sp,#8]; ldr r3,[pc,#0x138] (-> 0x1EE44); adds r0,r7,#0; mov r1,sl; bl 0x0801EBCC; nops
    s = 0x01ECFC
    code = struct.pack("<9H", 0xAB02, 0x2284, 0x801A, 0x2200, 0x805A, 0x9A02, 0x4B4E, 0x1C38, 0x4651)
    code += bl(s + len(code), 0x01EBCC)
    end = 0x01ED20
    code += struct.pack("<H", 0x46C0) * ((end - s - len(code)) // 2)
    assert len(code) == end - s
    rom[s:end] = code
    raw = PTS.encode("ascii") + b"\0"
    rom[STR_AT:STR_AT + len(raw)] = raw
    struct.pack_into("<I", rom, 0x01EE44, ROM_BASE + STR_AT)
    # default deck name letter: adds r0,#0x41; strb r0,[r5,#0]
    rom[0x0279CA:0x0279CE] = struct.pack("<HH", 0x3041, 0x7028)
    rom[0x027D1A:0x027D1E] = struct.pack("<HH", 0x3041, 0x7028)  # shop names, same code
    return "codefix: profile-card list label length, Fukuwarai slot unit 'pt', deck/shop names A-E"
