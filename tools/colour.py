#!/usr/bin/env python3
"""Carry the Japanese colour spans (0x01..0x07 start, 0x1A end) onto the English words.

English markup: {cN}word{/c}  (N = 1..7). fit.py treats it as zero width; fit.encode emits the bytes.
For translated lines without markup, carry() finds each coloured Japanese term's English
equivalent (TERMS, from glossary.md) in the English text and wraps its first unused match.
Lines whose spans cannot be placed are reported (build_report.json 'colour'); write the markup by
hand in a work/tl/out/<set>.zzzfix.tsv override for those.
"""
from __future__ import annotations

import re

# Japanese coloured term -> English regex (glossary.md)
TERMS = {
    "会員": r"Members?",
    "人気": r"Popularity",
    "金額": r"Funds",
    "販売": r"Selling",
    "商品": r"Merchandise",
    "広告": r"Advertising",
    "店力": r"Store Power",
    "評判": r"Reputation",
    "コスト": r"Cost",
    "暴発": r"Backfire",
}


def spans(raw: bytes) -> list[tuple[int, str]]:
    """[(colour, japanese text)] for each coloured span of a TEXT payload."""
    out = []
    i = 0
    b = raw.rstrip(b"\0")
    cur = None
    buf = bytearray()
    while i < len(b):
        c = b[i]
        if 1 <= c <= 7:
            cur, buf = c, bytearray()
            i += 1
            continue
        if c == 0x1A:
            if cur is not None:
                out.append((cur, bytes(buf).replace(b"\n", b"").decode("cp932", "replace")))
            cur = None
            i += 1
            continue
        if (0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC) and i + 1 < len(b):
            if cur is not None:
                buf += b[i:i + 2]
            i += 2
            continue
        if cur is not None:
            buf.append(c)
        i += 1
    return out


def carry(raw: bytes, en: str) -> tuple[str, list[str]]:
    """Return (english with markup, warnings)."""
    warn = []
    used: list[tuple[int, int]] = []
    marks = []  # (start, end, colour)
    for col, ja in spans(raw):
        pat = TERMS.get(ja)
        if not pat:
            warn.append(f"no English term for coloured {ja!r}")
            continue
        for m in re.finditer(pat, en, re.I):
            if any(not (m.end() <= a or m.start() >= b) for a, b in used):
                continue
            used.append((m.start(), m.end()))
            marks.append((m.start(), m.end(), col))
            break
        else:
            warn.append(f"coloured {ja!r} ({pat}) not found in English")
    for a, b, col in sorted(marks, reverse=True):
        en = en[:a] + f"{{c{col}}}" + en[a:b] + "{/c}" + en[b:]
    return en, warn
