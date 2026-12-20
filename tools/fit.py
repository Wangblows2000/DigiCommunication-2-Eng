#!/usr/bin/env python3
"""English text -> game bytes, and word-wrap to each message's box width.

Width unit = one half-width cell (6 px in the 12 px font). Full-width CP932 glyphs = 2 units.
Box widths per text context: text/boxes.json (docs/re/boxes.md); measured in the emulator.

usage: python3 tools/fit.py --report        overflow / wrap report over all English lines
       python3 tools/fit.py --width ID       box width (units) and lines/page for one id
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOXES = ROOT / "text" / "boxes.json"

# worst-case widths (units) of run-time substitutions (docs/re/substitutions.md)
TOKEN_W = {"$0": 10, "$1": 12, "$2": 12, "$3": 10, "$4": 16, "%s": 10, "%d": 4}
TOKEN_RE = re.compile(r"\$\d|%s|%d")
# colour markup (tools/colour.py): {c1}..{c7} start, {/c} end; zero width
COLOUR_RE = re.compile(r"\{c([1-7])\}|\{/c\}")

SUBST = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-",
         "\u00a0": " "}
SPECIAL = {"\u2665": b"\x85\x40", "\u2661": b"\x85\x40"}  # heart: game-private glyph 0x8540


class FitError(Exception):
    pass


CELL = 6  # px per box-width unit (boxes.json widths are in 6 px cells)
VWF = True  # half-width ASCII uses the variable-width font (tools/vwf.py)


FONT = "h6x12"  # font of the box being fitted; fit() sets it from the context's "font"


def char_w(ch: str) -> int:
    """Pixel advance of one character."""
    if ch == "\n":
        return 0
    if FONT == "h5x10":  # detail window: 5x10 (VWF) / 10x10 fonts, no letter spacing
        if ord(ch) < 0x80:
            import vwf
            return vwf.widths5().get(ord(ch), 5) if VWF else 5
        return 10
    if ord(ch) < 0x80:
        if VWF:
            import vwf
            return vwf.widths().get(ord(ch), CELL)
        return CELL
    return 2 * CELL


def text_w(s: str) -> int:
    w = 0
    i = 0
    while i < len(s):
        m = COLOUR_RE.match(s, i)
        if m:
            i = m.end()
            continue
        m = TOKEN_RE.match(s, i)
        if m:
            w += TOKEN_W[m.group()] * CELL
            i = m.end()
            continue
        w += char_w(s[i])
        i += 1
    return w


def normalize(s: str) -> str:
    return "".join(SUBST.get(c, c) for c in s)


def encode(s: str) -> bytes:
    out = bytearray()
    parts = COLOUR_RE.split(s)  # text, colour digit|None, text, ...
    if len(parts) > 1:
        for k, p in enumerate(parts):
            if k % 2 == 0:
                out += encode(p)
            else:
                out.append(int(p) if p else 0x1A)
        return bytes(out)
    for ch in s:
        if ch == "\n":
            out.append(0x0A)
        elif ch in SPECIAL:
            out += SPECIAL[ch]
        elif 0x20 <= ord(ch) < 0x7F:
            out.append(ord(ch))
        else:
            try:
                b = ch.encode("cp932")
            except UnicodeEncodeError:
                raise FitError(f"no glyph for {ch!r} (U+{ord(ch):04X})")
            if len(b) == 1 and b[0] >= 0x80:
                raise FitError(f"half-width katakana {ch!r} not allowed")
            out += b
    return bytes(out)


def _tokens(line: str):
    """Split into words keeping spaces attached to the following break decision."""
    return re.findall(r"\S+|\s+", line)


def wrap(s: str, width: int) -> list[str]:
    """Greedy word wrap; explicit newlines are kept. Words longer than a line are split."""
    out = []
    for para in s.split("\n"):
        line = ""
        for tok in _tokens(para):
            if tok.isspace():
                if line:
                    line += " "
                continue
            cand = (line + tok) if not line or line.endswith(" ") else line + tok
            if text_w(cand.rstrip()) <= width:
                line = cand
                continue
            if line.strip():
                out.append(line.rstrip())
            line = ""
            while text_w(tok) > width:  # hard split an over-long word
                cut = len(tok)
                while cut > 1 and text_w(tok[:cut]) > width:
                    cut -= 1
                out.append(tok[:cut])
                tok = tok[cut:]
            line = tok
        out.append(line.rstrip())
    return out


class Boxes:
    """Box geometry by message id. boxes.json: {"default": {...}, "records": {rec: ctx},
    "contexts": {ctx: {"width": units, "lines": n, "note": ...}}, "ids": {id: ctx}}"""

    def __init__(self, path: Path = BOXES):
        self.cfg = json.loads(path.read_text("utf-8")) if path.exists() else {}
        self.ctx = self.cfg.get("contexts", {"bubble": {"width": 16, "lines": 5}})
        self.rec = self.cfg.get("records", {})
        self.ids = self.cfg.get("ids", {})
        self.default = self.cfg.get("default", "bubble")

    def context(self, mid: str) -> str:
        if mid in self.ids:
            return self.ids[mid]
        return self.rec.get(mid.split(":")[0], self.default)

    def geometry(self, mid: str) -> dict:
        return self.ctx[self.context(mid)]


def sentence_pages(text: str, px: int, per: int, npg: int):
    """Split text into npg pages of <= per wrapped lines, each page break at a sentence end
    (". ", "! ", "? " or a newline). Most even split wins; None when no such split exists."""
    if npg <= 1:
        lines = wrap(text, px)
        return [lines] if len(lines) <= per else None
    best = None
    for m in re.finditer(r"[.!?](?: |\n)|\n", text):
        a, b = text[:m.start() + (0 if m.group() == "\n" else 1)], text[m.end():]
        la = wrap(a, px)
        if not b.strip() or len(la) > per:
            continue
        rest = sentence_pages(b, px, per, npg - 1)
        if rest is None:
            continue
        cand = [la] + rest
        score = max(len(p) for p in cand)
        if best is None or score < best[0]:
            best = (score, cand)
    return best[1] if best else None


def fit(mid: str, en: str, boxes: Boxes) -> tuple[str, list[str]]:
    """Return (wrapped text, warnings)."""
    global FONT
    g = boxes.geometry(mid)
    px = g.get("px", g["width"] * CELL)  # engine wraps when x + glyph > box px (0x08070FC8)
    FONT = g.get("font", "h6x12")
    try:
        lines = wrap(normalize(en), px)
        if g.get("hard") and not g.get("pages") and len(lines) > g["lines"] and re.match(r"\[[^\]\n]*\]\n", normalize(en)):
            # a window that cannot page: run the "[Jamming]" header into the text to save a line
            lines = wrap(re.sub(r"\]\n", "] ", normalize(en), count=1), px)
        warn = []
        for ln in lines:
            if not TOKEN_RE.search(ln) and text_w(ln) > px:
                warn.append(f"line over {px}px: {ln!r}")
    finally:
        FONT = "h6x12"
    if g.get("pages"):
        # window that cannot scroll but pages on 0x0C (tools/pager.py). The last line of a page
        # shares the row with the "<-1/2->" indicator (drawn whenever the window has 2+ pages,
        # also for a card's own second page), so it is kept to last_px.
        # One page if it fits that way; else balanced pages of at most n-1 full lines.
        n, last_px = g["lines"], g.get("last_px", px)
        FONT = g.get("font", "h6x12")
        try:
            fits = len(lines) < n or (len(lines) == n and text_w(lines[-1]) <= last_px)
        finally:
            FONT = "h6x12"
        if fits:
            return "\n".join(lines), warn
        # the indicator shares the last row only where last_px is set (detail window); the card
        # explanation window (effect90) draws it on its own surface, so pages there hold n lines
        per = n - 1 if "last_px" in g else n
        npg = -(-len(lines) // per)
        k = -(-len(lines) // npg)
        if g.get("sentence_pages"):
            # break pages at a sentence end (no "...customers. The | higher the level" splits)
            FONT = g.get("font", "h6x12")
            try:
                pg = sentence_pages(normalize(en), px, per, npg)
            finally:
                FONT = "h6x12"
            if pg:
                return "\f".join("\n".join(p) for p in pg), warn
        pages = [lines[i:i + k] for i in range(0, len(lines), k)]
        return "\f".join("\n".join(p) for p in pages), warn
    if g.get("engine_wrap"):
        # the dialogue renderer word-wraps itself (tools/bubblewrap.py) for the bubble size the
        # scene picks; breaks fitted for 108 px left orphan words in the 84-px bubbles
        # ("Keep playing / right / to the end"). Only the translator's own newlines are kept.
        return normalize(en), warn
    return "\n".join(lines), warn


def load_english() -> dict[str, str]:
    """All English by id (script batches; tools/tlcheck.py merge rules)."""
    import glob
    sys.path.insert(0, str(ROOT / "tools"))
    import os
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        import tlcheck
        en = {}
        names = sorted({Path(f).name.split(".")[0] for f in glob.glob("work/tl/out/batch*.tsv")})
        names.append("engine")  # engine-owned lines (tools/untl.py ids; work/tl/flags/engine.tsv)
        for n in names:
            d, _ = tlcheck.load_named(n)
            en.update(d)
        return en
    finally:
        os.chdir(cwd)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--width")
    a = ap.parse_args()
    boxes = Boxes()
    if a.width:
        print(boxes.context(a.width), boxes.geometry(a.width))
        return 0
    en = load_english()
    bad = 0
    pages = 0
    for mid, s in sorted(en.items()):
        txt, warn = fit(mid, s, boxes)
        g = boxes.geometry(mid)
        n = max(p.count("\n") + 1 for p in txt.split("\f"))  # lines on the fullest page
        if n > g.get("lines", 99) and g.get("hard"):
            bad += 1  # window cannot page: extra lines corrupt the screen
            if a.report:
                print(f"HARD {mid} [{boxes.context(mid)}] {n} lines > {g['lines']} (no paging)")
        elif n > g.get("lines", 99):
            pages += 1
            if a.report:
                print(f"PAGES {mid} [{boxes.context(mid)}] {n} lines > {g['lines']}/page")
        for w in warn:
            bad += 1
            if a.report:
                print(f"OVER {mid} [{boxes.context(mid)}] {w}")
        try:
            encode(txt)
        except FitError as e:
            bad += 1
            print(f"ENC {mid}: {e}")
    print(f"{len(en)} lines, {bad} problems, {pages} spill onto an extra page")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
