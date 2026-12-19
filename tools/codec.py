#!/usr/bin/env python3
"""GBA BIOS codecs (LZ77 0x10, Huffman 0x24/0x28, RLE 0x30) and MCM record parsing.

MCM record (docs/re/records.md):
  +0  'MCM\\0'
  +4  u32 total decompressed size
  +8  u32 chunk size (always 0x1000): the payload is cut into chunks, each stored separately
  +12 u32 section (chunk) count
  +16 u8  outer codec   0 none, 1 RLE, 2 LZ77, 3 Huffman
  +17 u8  inner codec   (only with outer=3) 0 none, 1 RLE, 2 LZ77: Huffman wraps an RLE/LZ77 block
  +18 u16 0
  +20 u32[count] section pointers (0x08xxxxxx); the first points right after the table.
Sections are laid out back to back, 4-byte aligned.
"""
from __future__ import annotations

import re
import struct

ROM_BASE = 0x08000000


class DecodeError(Exception):
    pass


# ---------------------------------------------------------------- LZ77
def lz77_decode(src: bytes, off: int = 0, want_end: bool = False):
    if src[off] != 0x10:
        raise DecodeError(f"not LZ77 at {off:#x}")
    size = int.from_bytes(src[off + 1:off + 4], "little")
    out = bytearray()
    pos = off + 4
    while len(out) < size:
        flags = src[pos]; pos += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                b1, b2 = src[pos], src[pos + 1]; pos += 2
                n = (b1 >> 4) + 3
                d = (((b1 & 0xF) << 8) | b2) + 1
                if d > len(out):
                    raise DecodeError("LZ77 backref before start")
                for _ in range(n):
                    out.append(out[-d])
            else:
                out.append(src[pos]); pos += 1
    out = bytes(out[:size])
    return (out, pos - off) if want_end else out


def lz77_encode(data: bytes, min_disp: int = 2) -> bytes:
    """Greedy longest-match LZ77 (nearest match wins ties). min_disp=2 keeps it VRAM-safe."""
    n = len(data)
    out = bytearray([0x10]) + n.to_bytes(3, "little")
    head: dict[bytes, list[int]] = {}
    i = 0
    while i < n:
        flag_pos = len(out); out.append(0); flags = 0
        for bit in range(8):
            if i >= n:
                break
            best_len = 0; best_d = 0
            if i + 3 <= n:
                for j in reversed(head.get(data[i:i + 3], ())):
                    d = i - j
                    if d > 0x1000:
                        break
                    if d < min_disp:
                        continue
                    L = 3; mx = min(18, n - i)
                    while L < mx and data[j + L] == data[i + L]:
                        L += 1
                    if L > best_len:
                        best_len, best_d = L, d
                        if L == 18:
                            break
            if best_len >= 3:
                flags |= 0x80 >> bit
                v = ((best_len - 3) << 12) | (best_d - 1)
                out += bytes([v >> 8, v & 0xFF])
                step = best_len
            else:
                out.append(data[i]); step = 1
            for k in range(i, i + step):
                if k + 3 <= n:
                    head.setdefault(data[k:k + 3], []).append(k)
            i += step
        out[flag_pos] = flags
    while len(out) % 4:
        out.append(0)
    return bytes(out)


# ---------------------------------------------------------------- RLE
def rle_decode(src: bytes, off: int = 0, want_end: bool = False):
    if src[off] != 0x30:
        raise DecodeError(f"not RLE at {off:#x}")
    size = int.from_bytes(src[off + 1:off + 4], "little")
    out = bytearray(); pos = off + 4
    while len(out) < size:
        f = src[pos]; pos += 1
        if f & 0x80:
            out += bytes([src[pos]]) * ((f & 0x7F) + 3); pos += 1
        else:
            c = (f & 0x7F) + 1
            out += src[pos:pos + c]; pos += c
    out = bytes(out[:size])
    return (out, pos - off) if want_end else out


def rle_encode(data: bytes) -> bytes:
    out = bytearray([0x30]) + len(data).to_bytes(3, "little")
    i = 0; n = len(data); lit = bytearray()

    def flush():
        while lit:
            c = lit[:128]; del lit[:128]
            out.append(len(c) - 1); out.extend(c)
    while i < n:
        r = 1
        while i + r < n and r < 130 and data[i + r] == data[i]:
            r += 1
        if r >= 3:
            flush(); out += bytes([0x80 | (r - 3), data[i]]); i += r
        else:
            lit.append(data[i]); i += 1
    flush()
    while len(out) % 4:
        out.append(0)
    return bytes(out)


# ---------------------------------------------------------------- Huffman
def huff_decode(src: bytes, off: int = 0, want_end: bool = False):
    bits = src[off] & 0x0F
    if src[off] & 0xF0 != 0x20 or bits not in (4, 8):
        raise DecodeError(f"not Huffman at {off:#x}")
    size = int.from_bytes(src[off + 1:off + 4], "little")
    ts = off + 4
    pos = ts + (src[ts] + 1) * 2
    root = ts + 1; node = root
    out = bytearray(); pending = None
    while len(out) < size:
        word = int.from_bytes(src[pos:pos + 4], "little"); pos += 4
        for sh in range(31, -1, -1):
            if len(out) >= size:
                break
            b = (word >> sh) & 1
            e = src[node]
            child = (node & ~1) + (e & 0x3F) * 2 + 2
            leaf = e & (0x40 if b else 0x80)
            node = child + b
            if leaf:
                v = src[node]
                if bits == 8:
                    out.append(v)
                elif pending is None:
                    pending = v & 0xF
                else:
                    out.append(((v & 0xF) << 4) | pending); pending = None
                node = root
    out = bytes(out[:size])
    return (out, pos - off) if want_end else out


def _huff_tree(freq: dict[int, int]):
    import heapq
    syms = sorted(s for s in freq if freq[s])
    if len(syms) == 1:
        syms.append((syms[0] + 1) % 256)
        freq = dict(freq); freq[syms[1]] = 0
    heap = [(freq[s], k, s) for k, s in enumerate(syms)]
    heapq.heapify(heap); k = len(heap)
    while len(heap) > 1:
        a = heapq.heappop(heap); b = heapq.heappop(heap)
        heapq.heappush(heap, (a[0] + b[0], k, (a[2], b[2]))); k += 1
    return heap[0][2]


def _huff_layout(tree) -> bytes:
    """Serialize a tree (tuple = internal, int = leaf) in GBA format.
    Node byte: bits0-5 offset to its child pair, bit7 child0 is leaf, bit6 child1 is leaf;
    pair address = (node & ~1) + off*2 + 2. Pairs placed in BFS order (offsets checked)."""
    from collections import deque
    table = [0, 0]
    q = deque([(1, tree)])
    while q:
        slot, node = q.popleft()
        if not isinstance(node, tuple):
            table[slot] = node
            continue
        pair = len(table)
        table += [0, 0]
        off = (pair - (slot & ~1) - 2) // 2
        if off > 63:
            raise ValueError("huffman tree offset overflow")
        v = off
        if not isinstance(node[0], tuple):
            v |= 0x80
        if not isinstance(node[1], tuple):
            v |= 0x40
        table[slot] = v
        q.append((pair, node[0])); q.append((pair + 1, node[1]))
    while len(table) % 4:
        table.append(0)
    table[0] = len(table) // 2 - 1
    return bytes(table)


def huff_encode(data: bytes, bits: int = 4) -> bytes:
    if bits == 4:
        syms = []
        for b in data:
            syms += [b & 0xF, b >> 4]
    else:
        syms = list(data)
    freq: dict[int, int] = {}
    for s in syms:
        freq[s] = freq.get(s, 0) + 1
    tree = _huff_tree(freq)
    codes = {}

    def walk(n, c):
        if isinstance(n, tuple):
            walk(n[0], c + "0"); walk(n[1], c + "1")
        else:
            codes[n] = c
    walk(tree, "")
    table = _huff_layout(tree)
    out = bytearray([0x20 | bits]) + len(data).to_bytes(3, "little") + table
    acc = 0; nb = 0
    for s in syms:
        for ch in codes[s]:
            acc = (acc << 1) | (ch == "1"); nb += 1
            if nb == 32:
                out += acc.to_bytes(4, "little"); acc = 0; nb = 0
    if nb:
        out += (acc << (32 - nb)).to_bytes(4, "little")
    return bytes(out)


# ---------------------------------------------------------------- dispatch
CODEC_NONE, CODEC_RLE, CODEC_LZ77, CODEC_HUFF = 0, 1, 2, 3


def decode_block(src: bytes, off: int, outer: int, inner: int, want_end: bool = False):
    """Decode one section stored with the record's codec pair. Returns bytes (and the
    stored byte count when want_end)."""
    if outer == CODEC_LZ77:
        return lz77_decode(src, off, want_end)
    if outer == CODEC_RLE:
        return rle_decode(src, off, want_end)
    if outer == CODEC_HUFF:
        mid, used = huff_decode(src, off, True)
        if inner == CODEC_LZ77:
            out = lz77_decode(mid, 0)
        elif inner == CODEC_RLE:
            out = rle_decode(mid, 0)
        else:
            out = mid
        return (out, used) if want_end else out
    raise DecodeError(f"codec {outer} is not compressed")


def encode_block(data: bytes, outer: int, inner: int, huff_bits: int = 4) -> bytes:
    if outer == CODEC_LZ77:
        return lz77_encode(data)
    if outer == CODEC_RLE:
        return rle_encode(data)
    if outer == CODEC_HUFF:
        mid = data
        if inner == CODEC_LZ77:
            mid = lz77_encode(data)
        elif inner == CODEC_RLE:
            mid = rle_encode(data)
        return huff_encode(mid, huff_bits)
    raise ValueError(outer)


# ---------------------------------------------------------------- MCM
class Record:
    def __init__(self, rom: bytes, off: int):
        self.off = off
        self.total, self.chunk, self.count = struct.unpack_from("<III", rom, off + 4)
        self.outer, self.inner = rom[off + 16], rom[off + 17]
        self.ptrs = [struct.unpack_from("<I", rom, off + 20 + 4 * i)[0] - ROM_BASE
                     for i in range(self.count)]
        self.huff_bits = rom[self.ptrs[0]] & 0xF if self.outer == CODEC_HUFF else 0
        self._rom = rom
        self._secs = None

    def sections(self):
        """[(decoded bytes, stored size)] per section."""
        if self._secs is None:
            res = []
            rem = self.total
            for p in self.ptrs:
                take = min(self.chunk, rem)
                if self.outer == CODEC_NONE:
                    res.append((bytes(self._rom[p:p + take]), take))
                else:
                    res.append(decode_block(self._rom, p, self.outer, self.inner, True))
                rem -= take
            self._secs = res
        return self._secs

    def payload(self) -> bytes:
        return b"".join(s for s, _ in self.sections())

    def stored_end(self) -> int:
        """ROM offset just past the last section (4-aligned)."""
        return self.ptrs[-1] + ((self.sections()[-1][1] + 3) & ~3)

    def codec_name(self) -> str:
        names = {0: "none", 1: "rle", 2: "lz77", 3: f"huff{self.huff_bits}"}
        s = names.get(self.outer, f"?{self.outer}")
        if self.outer == CODEC_HUFF and self.inner:
            s += "+" + names[self.inner]
        return s


def iter_records(rom: bytes):
    for m in re.finditer(b"MCM\x00", rom):
        o = m.start()
        if o % 4 or o + 24 > len(rom):
            continue
        tot, ch, cnt = struct.unpack_from("<III", rom, o + 4)
        if not (1 <= cnt <= 64) or ch != 0x1000:
            continue
        p0 = struct.unpack_from("<I", rom, o + 20)[0] - ROM_BASE
        if p0 != o + 20 + 4 * cnt:
            continue
        yield Record(rom, o)


def encode_record_sections(payload: bytes, rec: Record) -> list[bytes]:
    out = []
    for i in range(0, max(len(payload), 1), rec.chunk):
        part = payload[i:i + rec.chunk]
        if rec.outer == CODEC_NONE:
            out.append(part)
        else:
            out.append(encode_block(part, rec.outer, rec.inner, rec.huff_bits or 4))
    return out


if __name__ == "__main__":
    import sys
    from collections import Counter
    rom = open(sys.argv[1], "rb").read()
    print(Counter(r.codec_name() for r in iter_records(rom)))
