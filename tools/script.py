#!/usr/bin/env python3
"""Event script bytecode (interpreter at 0x080478D8, docs/re/script.md).

A DSC header sits right before each script MCM record:
    'DSC\\0'  u32 0  u32 ptr->MCM  u32 N  u32 offsets[N+1]   (byte offsets into the decoded payload)
Script i is payload[offsets[i]:offsets[i+1]]; it is copied to the heap on its own, so jump
targets are u16 *word indices relative to the script start*.

Instruction = u16 opcode + u16 args. Arg counts (from the interpreter's switch):
"""
from __future__ import annotations

import re
import struct

ROM_BASE = 0x08000000

# opcode -> fixed number of u16 args; 3 and 10 are variable (handled below)
ARGC = {0: 0, 1: 3, 2: 1, 4: 0, 5: 2, 6: 1, 7: 1, 8: 6, 12: 1, 23: 1, 24: 1, 28: 1, 29: 1,
        30: 0, 33: 1, 35: 1, 36: 2, 37: 1, 38: 0}
OP_END, OP_TEXT, OP_SWITCH = 0, 3, 10
# op 9 (profile-card interpreter, record 0xD2F428 only): inline choice list
#   u16 9, u16 n_options, u16 len, len bytes "opt1\nopt2\0" padded even. No jump targets.
OP_CHOICE = 9
TEXT_OPS = (OP_TEXT, OP_CHOICE)


class ScriptError(Exception):
    pass


def find_dsc(rom: bytes) -> dict[int, tuple[int, list[int]]]:
    """MCM offset -> (DSC offset, boundary offsets)."""
    out = {}
    for m in re.finditer(b"DSC\x00", rom):
        o = m.start()
        if o % 4:
            continue
        zero, ptr, n = struct.unpack_from("<III", rom, o + 4)
        if zero or not (ROM_BASE <= ptr < ROM_BASE + len(rom)) or not (1 <= n <= 4096):
            continue
        offs = list(struct.unpack_from(f"<{n + 1}I", rom, o + 16))
        out[ptr - ROM_BASE] = (o, offs)
    return out


def parse(seg: bytes):
    """Decode one script. Returns list of (byte_pos, opcode, args_words, text_bytes|None).
    For OP_SWITCH args = [n, t1..tn] (targets are word indices)."""
    ins = []
    pos = 0
    n = len(seg)
    while pos < n:
        if pos + 2 > n:
            raise ScriptError(f"truncated at {pos:#x}")
        op = int.from_bytes(seg[pos:pos + 2], "little")
        if op == OP_TEXT:
            ln = int.from_bytes(seg[pos + 2:pos + 4], "little")
            ins.append((pos, op, [ln], seg[pos + 4:pos + 4 + ln]))
            pos += 4 + ((ln + 1) & ~1)
            continue
        if op == OP_CHOICE:
            k = int.from_bytes(seg[pos + 2:pos + 4], "little")
            ln = int.from_bytes(seg[pos + 4:pos + 6], "little")
            ins.append((pos, op, [k, ln], seg[pos + 6:pos + 6 + ln]))
            pos += 6 + ((ln + 1) & ~1)
            continue
        if op == OP_SWITCH:
            k = int.from_bytes(seg[pos + 2:pos + 4], "little")
            args = [k] + [int.from_bytes(seg[pos + 4 + 2 * i:pos + 6 + 2 * i], "little") for i in range(k)]
            ins.append((pos, op, args, None))
            pos += 4 + 2 * k
            continue
        if op not in ARGC:
            raise ScriptError(f"unknown opcode {op:#x} at {pos:#x}")
        c = ARGC[op]
        args = [int.from_bytes(seg[pos + 2 + 2 * i:pos + 4 + 2 * i], "little") for i in range(c)]
        ins.append((pos, op, args, None))
        pos += 2 + 2 * c
    if pos != n:
        raise ScriptError(f"ran past end {pos:#x} > {n:#x}")
    return ins


def assemble(ins, new_text: dict[int, bytes]) -> bytes:
    """Re-emit a parsed script, replacing text payloads (keyed by byte_pos of the TEXT op;
    value = full payload incl. NUL padding, even length) and fixing every switch target."""
    # new positions
    newpos = {}
    p = 0
    for pos, op, args, text in ins:
        newpos[pos] = p
        if op == OP_TEXT:
            payload = new_text.get(pos, text)
            p += 4 + len(payload) + (len(payload) & 1)
        elif op == OP_CHOICE:
            payload = new_text.get(pos, text)
            p += 6 + len(payload) + (len(payload) & 1)
        else:
            p += 2 + 2 * len(args)
    end = p
    out = bytearray()
    for pos, op, args, text in ins:
        if op == OP_TEXT:
            payload = new_text.get(pos, text)
            if len(payload) & 1:
                payload += b"\x00"
            out += struct.pack("<HH", op, len(payload)) + payload
        elif op == OP_CHOICE:
            payload = new_text.get(pos, text)
            if len(payload) & 1:
                payload += b"\x00"
            n_opt = payload.rstrip(b"\0").count(b"\n") + 1
            out += struct.pack("<HHH", op, n_opt, len(payload)) + payload
        elif op == OP_SWITCH:
            tg = []
            for t in args[1:]:
                if t * 2 not in newpos:
                    if t * 2 == len(b"") or t * 2 >= 0x10000:
                        raise ScriptError(f"switch target {t:#x} not on an instruction")
                    raise ScriptError(f"switch target {t:#x} not on an instruction")
                tg.append(newpos[t * 2] // 2)
            out += struct.pack(f"<{1 + len(args)}H", op, args[0], *tg)
        else:
            out += struct.pack(f"<{1 + len(args)}H", op, *args)
    assert len(out) == end
    return bytes(out)
