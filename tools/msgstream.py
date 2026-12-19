#!/usr/bin/env python3
"""Message records inside a decoded MCM script payload.

    03 00  <u16 length>  <length bytes: CP932 text, 0x0A breaks, NUL terminated, padded even>

Ids in text/ja/messages.json are '<record hex>:<header offset decimal>'.
"""
from __future__ import annotations

TEXT_TAG = b"\x03\x00"


class Message:
    __slots__ = ("header", "start", "length", "raw")

    def __init__(self, header, start, length, raw):
        self.header, self.start, self.length, self.raw = header, start, length, raw

    @property
    def end(self):
        return self.start + self.length


def parse_at(blob: bytes, headers) -> dict[int, Message]:
    """Messages at known header offsets (from messages.json)."""
    out = {}
    for h in headers:
        if blob[h:h + 2] != TEXT_TAG:
            raise ValueError(f"no text tag at {h:#x}")
        n = int.from_bytes(blob[h + 2:h + 4], "little")
        out[h] = Message(h, h + 4, n, blob[h + 4:h + 4 + n])
    return out


def pad_payload(text: bytes) -> bytes:
    p = text + b"\x00"
    if len(p) % 2:
        p += b"\x00"
    return p
