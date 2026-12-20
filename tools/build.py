#!/usr/bin/env python3
"""Build build/nyo_en.gba from the Japanese ROM and the English text.

  python3 tools/build.py [--out build/nyo_en.gba] [--marker] [--only REC,...] [--no-gfx]

Steps (docs/re/build.md):
 1. verify the original ROM hash;
 2. patch fonts (half-width '~' glyph);
 3. for every script record (MCM + DSC header): decode, replace TEXT ops with fitted English
    (word-wrapped to the box width from text/boxes.json), re-assemble each script with every
    switch target fixed (tools/script.py), rewrite the DSC offset table, re-encode with the
    record's own codec pair, write in place if it fits, else relocate the whole MCM to free
    space and repoint the DSC;
 4. raw UI strings (text/ja/ui.json): in place, or relocated with their pointers updated;
 5. graphics: tools/gfx/insert.py apply(rom) if present;
 6. pad to 32 MiB only if something was placed past 16 MiB.
Lines with no English stay Japanese. Any overflow or unknown glyph fails the build.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
os.chdir(ROOT)

import codec  # noqa: E402
import colour  # noqa: E402
import fit  # noqa: E402
import script  # noqa: E402

ROM_PATH = ROOT / "rom" / "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba"
ROM_SHA1 = "177a4d01a88a512cbc8dc5927b55999169359bbc"
ROM_BASE = 0x08000000
# free space for text (graphics owns 0x1800000..0x1FFFFFF, docs/graphics-brief.md)
# 0xFC0000..0xFC0100 holds the VWF hook (tools/vwf.py), 0xFC0100..0xFC1000 the Latin name entry
# (tools/nameentry.py: hook, relocated 8x8 grid font, kana grid copy) up to 0xFC1400,
# 0xFC1400..0xFC1500 the detail-window pager (tools/pager.py), 0xFC1500..0xFC1900 the big-banner
# composer (tools/banner.py), 0xFC1900..0xFC1B00 money formatting (tools/money.py),
# 0xFC1B00..0xFC1C00 renderer word wrap (tools/wordwrap.py), 0xFC1C00..0xFC1C20 code-fix strings
# (tools/codefix.py), 0xFC1C20..0xFC1D00 the card explanation window pager (tools/effpager.py),
# 0xFC1D00..0xFC1E00 unused (was results shop points), 0xFC1E00..0xFC1F00 dialogue bubble
# word wrap (tools/bubblewrap.py), 0xFC1F00..0xFC2100 results shop points + Manager Ranking value
# (tools/points.py)
FREE = [(0xFC2100, 0x1000000), (0x1000000, 0x1800000)]

H6X12 = 0xDD58E0
H5X10 = 0xDD514C
H4X8 = 0xDD61B4


class Arena:
    def __init__(self, ranges):
        self.ranges = [list(r) for r in ranges]
        self.high = 0

    def take(self, size: int) -> int:
        size = (size + 3) & ~3
        for r in self.ranges:
            if r[0] + size <= r[1]:
                at = r[0]
                r[0] += size
                self.high = max(self.high, r[0])
                return at
        raise SystemExit(f"out of free ROM space for {size} bytes")


def die(msg):
    raise SystemExit(f"BUILD FAILED: {msg}")


# ------------------------------------------------------------------ fonts
TILDE = {  # rows of '~' per font (glyph width w): bit pattern strings
    (6, 12): ["......", "......", "......", "......", ".##..#", "#..##.", "......", "......",
              "......", "......", "......", "......"],
    (5, 10): [".....", ".....", ".....", ".##.#", "#.##.", ".....", ".....", ".....", ".....", "....."],
    (4, 8): ["....", "....", ".#.#", "#.#.", "....", "....", "....", "...."],
}


def patch_glyph(rom: bytearray, hdr: int, code: int, rows: list[str]):
    w, h = rom[hdr + 5], rom[hdr + 6]
    n, sz = struct.unpack_from("<HH", rom, hdr + 8)
    data = struct.unpack_from("<I", rom, hdr + 16)[0] - ROM_BASE
    bpr = (sz - 2) // h
    for i in range(n):
        p = data + i * sz
        if struct.unpack_from(">H", rom, p)[0] == code:
            for y, r in enumerate(rows):
                v = 0
                for x, c in enumerate(r):
                    if c == "#":
                        v |= 1 << (bpr * 8 - 1 - x)
                rom[p + 2 + y * bpr:p + 2 + (y + 1) * bpr] = v.to_bytes(bpr, "big")
            return
    die(f"glyph {code:#x} not in font {hdr:#x}")


def patch_fonts(rom: bytearray):
    for hdr in (H6X12, H5X10, H4X8):
        w, h = rom[hdr + 5], rom[hdr + 6]
        patch_glyph(rom, hdr, 0x7E, TILDE[(w, h)])


# ------------------------------------------------------------------ text sources
def strip_ctrl(b: bytes) -> str:
    """Decode a TEXT payload as messages.json does: drop inline controls (colour 0x01-0x07,
    0x1A), 0x8540 -> heart."""
    b = b.rstrip(b"\0")
    out = []
    i = 0
    while i < len(b):
        c = b[i]
        if c < 0x20 and c != 0x0A:
            i += 1
            continue
        if (0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC) and i + 1 < len(b):
            pair = b[i:i + 2]
            out.append("♡" if pair == b"\x85\x40" else pair.decode("cp932", "replace"))
            i += 2
            continue
        out.append(bytes([c]).decode("cp932", "replace"))
        i += 1
    return "".join(out)


def load_sources():
    ja = json.loads((ROOT / "text/ja/messages.json").read_text("utf-8"))
    known = {l["id"] for r in ja for l in r["lines"]}
    en = fit.load_english()
    rec_en = {}
    recj = ROOT / "text/ja/recovered.json"
    if recj.exists():
        import tlcheck
        keys = json.loads(recj.read_text("utf-8"))
        d, _ = tlcheck.load_named("rec")
        for i, k in enumerate(keys):
            v = d.get(f"rec:{i:03d}")
            if v and v.strip() and v.strip() != "KEEP":
                rec_en[k] = v
    return known, en, rec_en


# ------------------------------------------------------------------ records
def build_records(rom: bytearray, orig: bytes, arena: Arena, en: dict, rec_en: dict, known: set,
                  marker: bool, only, boxes, report: dict):
    dsc = script.find_dsc(orig)
    stats = dict(records=0, inplace=0, relocated=0, lines=0, rec_lines=0, fixed_slot=0)
    untranslated = []
    for mcm, (d_off, offs) in sorted(dsc.items()):
        if only and mcm not in only:
            continue
        try:
            rec = codec.Record(orig, mcm)
            blob = rec.payload()
        except Exception:
            continue
        if offs[-1] != len(blob):
            continue
        try:
            scripts = [script.parse(blob[a:b]) for a, b in zip(offs, offs[1:])]
        except script.ScriptError:
            scripts = None
        # collect replacements: absolute header offset -> english
        texts = {}
        if scripts is None:
            # different interpreter: fixed-slot in place only (messages keep their length)
            hdrs = [int(m.split(":")[1]) for m in en if m.split(":")[0] == f"{mcm:#x}"]
            if not hdrs:
                continue
            import msgstream
            msgs = msgstream.parse_at(blob, hdrs)
            new = bytearray(blob)
            for h, m in msgs.items():
                mid = f"{mcm:#x}:{h}"
                txt, warn = fit.fit(mid, en[mid], boxes)
                p = msgstream.pad_payload(fit.encode(txt))
                if len(p) > m.length:
                    die(f"{mid}: fixed-slot message needs {len(p)} > {m.length} bytes")
                new[m.start:m.end] = p.ljust(m.length, b"\0")
                stats["fixed_slot"] += 1
            payloads = [bytes(new)]
            new_offs = offs
        else:
            payloads = []
            new_offs = [0]
            for (a, b), ins in zip(zip(offs, offs[1:]), scripts):
                repl = {}
                for pos, op, args, tx in ins:
                    if op not in script.TEXT_OPS:
                        continue
                    mid = f"{mcm:#x}:{a + pos}"
                    s = None
                    if mid in en and en[mid].strip():
                        s = en[mid]
                        stats["lines"] += 1
                    elif mid not in known:
                        key = strip_ctrl(tx)
                        if key in rec_en:
                            s = rec_en[key]
                            stats["rec_lines"] += 1
                    if marker:
                        s = f"[{mcm:x}:{a + pos}] " + (s or "")
                    if s is None:
                        if mid in known or any(0x81 <= c for c in tx):
                            untranslated.append(mid)
                        continue
                    if any(1 <= c <= 7 for c in tx) and "{c" not in s:
                        s, cw = colour.carry(tx, s)
                        for w in cw:
                            report.setdefault("colour", []).append(f"{mid}: {w}")
                    if s.startswith("RAW:"):  # test override: no wrapping (measure the engine)
                        txt, warn = s[4:], []
                    elif op == script.OP_CHOICE:  # inline choice list: one option per line
                        txt, warn = fit.normalize(s), []
                    else:
                        txt, warn = fit.fit(mid, s, boxes)
                    for w in warn:
                        report.setdefault("warnings", []).append(f"{mid}: {w}")
                    try:
                        raw = fit.encode(txt)
                    except fit.FitError as e:
                        die(f"{mid}: {e}")
                    repl[pos] = raw + b"\0"
                seg = script.assemble(ins, repl) if repl else blob[a:b]
                payloads.append(seg)
                new_offs.append(new_offs[-1] + len(seg))
            if all(p == blob[a:b] for p, a, b in zip(payloads, offs, offs[1:])):
                continue
        payload = b"".join(payloads)
        write_record(rom, orig, rec, payload, d_off, new_offs, arena, stats)
        stats["records"] += 1
    report["untranslated"] = untranslated
    return stats


def write_record(rom, orig, rec, payload, d_off, new_offs, arena, stats):
    secs = codec.encode_record_sections(payload, rec)
    # verify
    for i, s in enumerate(secs):
        part = payload[i * rec.chunk:(i + 1) * rec.chunk]
        back = s if rec.outer == codec.CODEC_NONE else codec.decode_block(s, 0, rec.outer, rec.inner)
        if back != part:
            die(f"record {rec.off:#x}: re-encode check failed")
    hdr = bytearray(b"MCM\x00")
    hdr += struct.pack("<III", len(payload), rec.chunk, len(secs))
    hdr += bytes([rec.outer, rec.inner, 0, 0])
    table_len = 4 * len(secs)
    body_start = len(hdr) + table_len
    body = bytearray()
    rel = []
    for s in secs:
        rel.append(len(body))
        body += s
        while len(body) % 4:
            body.append(0)
    size = body_start + len(body)
    old_size = rec.stored_end() - rec.off
    if size <= old_size:
        at = rec.off
        stats["inplace"] += 1
    else:
        at = arena.take(size)
        stats["relocated"] += 1
    for r in rel:
        hdr += struct.pack("<I", ROM_BASE + at + body_start + r)
    blob = bytes(hdr) + bytes(body)
    if at == rec.off:
        rom[at:at + old_size] = blob + bytes(old_size - len(blob))
    else:
        if at + size > len(rom):
            rom.extend(bytes(at + size - len(rom)))
        rom[at:at + size] = blob
    # DSC: pointer + offsets
    struct.pack_into("<I", rom, d_off + 8, ROM_BASE + at)
    n = struct.unpack_from("<I", rom, d_off + 12)[0]
    if len(new_offs) != n + 1:
        die(f"DSC {d_off:#x}: script count changed")
    struct.pack_into(f"<{n + 1}I", rom, d_off + 16, *new_offs)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="build/nyo_en.gba")
    ap.add_argument("--marker", action="store_true", help="prefix every message with its id")
    ap.add_argument("--only", help="comma list of record offsets to rebuild")
    ap.add_argument("--no-gfx", action="store_true")
    ap.add_argument("--no-ui", action="store_true")
    ap.add_argument("--extra", action="append", help="TSV of id<TAB>text overrides (tests)")
    ap.add_argument("--no-wordwrap", action="store_true", help="skip the drawer word wrap (tools/wordwrap.py)")
    a = ap.parse_args()

    orig = ROM_PATH.read_bytes()
    if hashlib.sha1(orig).hexdigest() != ROM_SHA1:
        die("original ROM hash mismatch (rom/ must hold the untouched Japanese dump)")
    rom = bytearray(orig)
    arena = Arena(FREE)
    boxes = fit.Boxes()
    report: dict = {}

    patch_fonts(rom)
    if fit.VWF:
        import vwf
        print(vwf.apply(rom))
    import nameentry
    print(nameentry.apply(rom))
    if fit.VWF:
        vwf.align_h5x10(rom)  # after nameentry: it copies h5x10 glyphs with their bearing
    import pager
    print(pager.apply(rom))
    import effpager
    print(effpager.apply(rom))
    import points
    print(points.apply(rom))
    import gridcolon
    print(gridcolon.apply(rom))
    import banner
    print(banner.apply(rom))
    import money
    print(money.apply(rom))
    import codefix
    print(codefix.apply(rom))
    if not a.no_wordwrap:
        import wordwrap
        print(wordwrap.apply(rom))
        import bubblewrap
        print(bubblewrap.apply(rom))
    known, en, rec_en = load_sources()
    extra_ov = {}
    for extra in a.extra or []:  # test overrides: id<TAB>text (script ids and ui:0x.. ids)
        for ln in Path(extra).read_text("utf-8").splitlines():
            if "\t" in ln:
                k, v = ln.split("\t", 1)
                en[k] = extra_ov[k] = v.replace("\\n", "\n")
    only = {int(x, 16) for x in a.only.split(",")} if a.only else None
    st = build_records(rom, orig, arena, en, rec_en, known, a.marker, only, boxes, report)
    print(f"script records rebuilt {st['records']} (in place {st['inplace']}, relocated "
          f"{st['relocated']}); English lines {st['lines']}, recovered {st['rec_lines']}, "
          f"fixed-slot {st['fixed_slot']}")
    if not a.no_ui and (ROOT / "tools" / "ui.py").exists():
        import ui
        for line in ui.apply(rom, orig, arena, marker=a.marker, extra=extra_ov):
            print(line)
    if not a.no_gfx and (ROOT / "tools" / "gfx" / "insert.py").exists():
        try:
            from gfx import insert as gfx_insert  # type: ignore
        except ImportError:
            sys.path.insert(0, str(ROOT))
            from tools.gfx import insert as gfx_insert  # type: ignore
        for line in gfx_insert.apply(rom):
            print("gfx:", line)
    print(points.glyphs(rom))  # after gfx: '.'/'M' into the slots the results grid draws
    if len(rom) > 0x1000000:
        rom.extend(bytes(0x2000000 - len(rom)))
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(bytes(rom))
    rep = ROOT / "build" / "build_report.json"
    rep.write_text(json.dumps({"stats": st, **report}, ensure_ascii=False, indent=1), "utf-8")
    print(f"untranslated script lines left Japanese: {len(report.get('untranslated', []))}; "
          f"wrap warnings: {len(report.get('warnings', []))} (build/build_report.json)")
    print(f"wrote {out} ({len(rom) // 0x100000} MiB) sha1 {hashlib.sha1(rom).hexdigest()}")


if __name__ == "__main__":
    main()
