"""GBA BIOS codecs: LZ77 (0x10), RLE (0x30), Huffman (0x24/0x28). Decode + encode.

decode_*(data, pos) -> (out_bytes, consumed_bytes)
encode_* -> bytes (4-byte aligned is NOT applied; caller pads)
"""
import heapq
import struct


# ---------------- LZ77 ----------------
def lz77_decode(d, pos=0):
    hdr = struct.unpack_from('<I', d, pos)[0]
    n, i, out = hdr >> 8, pos + 4, bytearray()
    while len(out) < n:
        f = d[i]; i += 1
        for b in range(8):
            if len(out) >= n:
                break
            if f & (0x80 >> b):
                hi, lo = d[i], d[i + 1]; i += 2
                ln, disp = (hi >> 4) + 3, ((hi & 0xF) << 8 | lo) + 1
                for _ in range(ln):
                    out.append(out[-disp])
            else:
                out.append(d[i]); i += 1
    return bytes(out[:n]), i - pos


def lz77_encode(data, vram_safe=True):
    """Optimal-parse LZ77 (minimum output bytes). vram_safe: no disp 1 (VRAM halfword writes)."""
    n = len(data)
    mind = 2 if vram_safe else 1
    # candidate matches per position: best (len,disp) for each length via hash of 3-byte prefixes
    heads = {}
    best = [None] * n  # list of (maxlen, disp) choices: we store for each pos the longest match per disp-agnostic length
    for i in range(n):
        key = data[i:i + 3]
        cands = heads.get(key)
        ml, md = 0, 0
        lens = {}
        if cands and len(key) == 3:
            for j in reversed(cands):
                disp = i - j
                if disp > 0x1000:
                    break
                if disp < mind:
                    continue
                l = 0
                lim = min(18, n - i)
                while l < lim and data[j + l] == data[i + l]:
                    l += 1
                if l >= 3 and l > ml:
                    ml, md = l, disp
                    if l == 18:
                        break
        best[i] = (ml, md)
        if len(key) == 3:
            lst = heads.setdefault(key, [])
            lst.append(i)
            if len(lst) > 512:
                del lst[:256]
    # DP over cost in bits*? cost: literal 8 bits+1 flag, match 16 bits + 1 flag -> use units of 1/8 byte
    INF = 1 << 60
    cost = [INF] * (n + 1)
    choice = [0] * (n + 1)
    cost[n] = 0
    for i in range(n - 1, -1, -1):
        c = 9 + cost[i + 1]; ch = 1
        ml, md = best[i]
        for l in range(3, ml + 1):
            cc = 17 + cost[i + l]
            if cc < c:
                c, ch = cc, l
        cost[i], choice[i] = c, ch
    out = bytearray(struct.pack('<I', 0x10 | (n << 8)))
    i = 0
    while i < n:
        fa = len(out); out.append(0); f = 0
        for b in range(8):
            if i >= n:
                break
            l = choice[i]
            if l >= 3:
                d = best[i][1] - 1
                f |= 0x80 >> b
                out.append(((l - 3) << 4) | (d >> 8)); out.append(d & 0xFF)
                i += l
            else:
                out.append(data[i]); i += 1
        out[fa] = f
    return bytes(out)


# ---------------- RLE ----------------
def rle_decode(d, pos=0):
    hdr = struct.unpack_from('<I', d, pos)[0]
    n, i, out = hdr >> 8, pos + 4, bytearray()
    while len(out) < n:
        f = d[i]; i += 1
        if f & 0x80:
            out += bytes([d[i]]) * ((f & 0x7F) + 3); i += 1
        else:
            k = (f & 0x7F) + 1
            out += d[i:i + k]; i += k
    return bytes(out[:n]), i - pos


def rle_encode(data):
    n = len(data)
    out = bytearray(struct.pack('<I', 0x30 | (n << 8)))
    i = 0
    lit = bytearray()

    def flush():
        while lit:
            k = min(128, len(lit))
            out.append(k - 1); out.extend(lit[:k]); del lit[:k]
    while i < n:
        j = i
        while j < n and j - i < 130 and data[j] == data[i]:
            j += 1
        if j - i >= 3:
            flush()
            out.append(0x80 | (j - i - 3)); out.append(data[i]); i = j
        else:
            lit.append(data[i]); i += 1
    flush()
    return bytes(out)


# ---------------- Huffman ----------------
def huff_decode(d, pos=0):
    hdr = struct.unpack_from('<I', d, pos)[0]
    bits, n = hdr & 0xF, hdr >> 8
    tree = pos + 4
    p = tree + (d[tree] + 1) * 2
    node = tree + 1
    out = bytearray(); half = None
    while len(out) < n:
        word = struct.unpack_from('<I', d, p)[0]; p += 4
        for k in range(31, -1, -1):
            bit = (word >> k) & 1
            cur = d[node]
            nxt = (node & ~1) + (cur & 0x3F) * 2 + 2 + bit
            leaf = cur & (0x40 if bit else 0x80)
            node = nxt
            if leaf:
                v = d[node]
                if bits == 4:
                    if half is None:
                        half = v
                    else:
                        out.append(half | (v << 4)); half = None
                else:
                    out.append(v)
                node = tree + 1
                if len(out) >= n:
                    break
    return bytes(out[:n]), p - pos


def _symbols(data, bits):
    if bits == 8:
        return list(data)
    s = []
    for b in data:
        s.append(b & 0xF); s.append(b >> 4)
    return s


def _codes_from_tree(d, tree):
    """Walk a BIOS tree at d[tree] -> {sym: bitstring}."""
    codes = {}

    def walk(node, prefix, depth):
        cur = d[node]
        for bit in (0, 1):
            nxt = (node & ~1) + (cur & 0x3F) * 2 + 2 + bit
            if cur & (0x40 if bit else 0x80):
                codes.setdefault(d[nxt], prefix + str(bit))
            else:
                if depth < 64:
                    walk(nxt, prefix + str(bit), depth + 1)
    walk(tree + 1, '', 0)
    return codes


def _layout_tree(root):
    """root = nested (left,right) tuples / int leaves. Returns tree bytes (with size byte) or None if offsets overflow.
    BFS layout: each internal node's two children are placed as a pair."""
    # slots: list of entries; entry is ('n', node) or ('l', sym)
    tbl = [None, None]  # index 0 = size byte placeholder, 1 = root
    tbl[1] = root
    # queue of (slot index) for internal nodes to expand
    q = [1] if not isinstance(root, int) else []
    out = {}
    qi = 0
    while qi < len(q):
        s = q[qi]; qi += 1
        node = tbl[s]
        base = len(tbl)
        if base % 2:
            tbl.append(None); base += 1
        tbl.extend([node[0], node[1]])
        off = (base - (s & ~1) - 2) // 2
        if off > 0x3F:
            return None
        v = off
        if isinstance(node[0], int):
            v |= 0x80
        else:
            q.append(base)
        if isinstance(node[1], int):
            v |= 0x40
        else:
            q.append(base + 1)
        out[s] = v
    b = bytearray(len(tbl) + (len(tbl) % 2))
    for i, e in enumerate(tbl):
        if i in out:
            b[i] = out[i]
        elif isinstance(e, int):
            b[i] = e
    while len(b) % 4:
        b.append(0)
    b[0] = len(b) // 2 - 1
    return bytes(b)


def _tree_codes(root):
    codes = {}

    def w(n, p):
        if isinstance(n, int):
            codes[n] = p or '0'
        else:
            w(n[0], p + '0'); w(n[1], p + '1')
    w(root, '')
    return codes


def _build_tree(freq, maxdepth=None):
    syms = sorted(freq)
    if len(syms) == 1:
        s = syms[0]
        return (s, (s + 1) & 0xFF)
    if maxdepth is None:
        h = [(f, i, s) for i, (s, f) in enumerate(sorted(freq.items()))]
        heapq.heapify(h)
        k = len(h)
        while len(h) > 1:
            f1, _, a = heapq.heappop(h); f2, _, b = heapq.heappop(h)
            heapq.heappush(h, (f1 + f2, k, (a, b))); k += 1
        return h[0][2]
    # length-limited: flatten frequencies until depth OK
    f = dict(freq)
    while True:
        t = _build_tree(f)
        if max(len(c) for c in _tree_codes(t).values()) <= maxdepth:
            return t
        f = {s: (v >> 1) + 1 for s, v in f.items()}


def _pack_bits(syms, codes):
    words = bytearray(); acc = 0; nb = 0
    for s in syms:
        for ch in codes[s]:
            acc = (acc << 1) | (ch == '1'); nb += 1
            if nb == 32:
                words += struct.pack('<I', acc); acc = 0; nb = 0
    if nb:
        words += struct.pack('<I', acc << (32 - nb))
    return bytes(words)


def huff_encode(data, bits=8, tree=None):
    """tree: optional original tree bytes (incl. size byte) to reuse. Returns bytes or None."""
    syms = _symbols(data, bits)
    hdr = struct.pack('<I', 0x20 | bits | (len(data) << 8))
    if tree is not None:
        codes = _codes_from_tree(tree, 0)
        if any(s not in codes for s in set(syms)):
            return None
        return hdr + bytes(tree) + _pack_bits(syms, codes)
    freq = {}
    for s in syms:
        freq[s] = freq.get(s, 0) + 1
    for md in (None, 16, 14, 12, 10, 9, 8):
        root = _build_tree(freq, md)
        tb = _layout_tree(root)
        if tb is not None:
            return hdr + tb + _pack_bits(syms, _tree_codes(root))
    return None


def decode(d, pos=0):
    k = d[pos] & 0xF0
    if k == 0x10:
        return lz77_decode(d, pos)
    if k == 0x20:
        return huff_decode(d, pos)
    if k == 0x30:
        return rle_decode(d, pos)
    raise ValueError('unknown stream 0x%02X at 0x%X' % (d[pos], pos))
