# Box widths

Unit = half-width cell (6 px). `text/boxes.json` (made by `tools/mkboxes.py`) maps record -> context and
card-record message ids -> context. `python3 tools/fit.py --width ID` shows one id;
`python3 tools/fit.py --report` lists lines that spill to a second page.

| context | width | lines/page | status |
|---|---|---|---|
| bubble16 | 16 | 6 | **measured**: 0xD303FC, ruler string wraps after 16 chars, page after 6 lines (engine pages itself) |
| wide24 | 24 | 6 | seen: shop/battle tutorial bubbles (0xD31D54 etc.) hold 24 chars; guess from Japanese breaks (12 full) |
| talk20 | 20 | 6 | guess from Japanese breaks (mission talk, goods descriptions) |
| card18 | 18 | 6 | guess (job/manager card effect texts break at 9 full-width) |
| name12 | 12 | 2 | guess: card name labels |

Engine wrap is in pixels: `x + glyph_w + 12 > box_px` (0x08070FC8); story bubble box_px = 108, so a
"16-cell" box holds 96 px of text. With the VWF the fitter wraps by pixels (width x 6 px). The battle
Gema box (0xD786F4 tutorial, work/qa/engine2/b2-b3.png) shows 24+ cells per line, consistent with wide24.

How the guesses are made: the Japanese authors broke lines by hand at the box width; mkboxes takes the
most common hand-broken line width per record (one hanging punctuation mark ignored) and snaps it to
12/16/18/20/24. Card records (0xD12000..0xD18FFF) hold several boxes, so each message is classed alone.
A wrong-but-narrower guess only wastes space; a wider guess lets the engine break mid-word. Card
screens (lines per box, whether they page) are not measured yet: see docs/status.md.

## Character/card detail window (measured, `detail20`)
Reached in the card phase: SELECT (mission goal banner), then A -> name label box + description
box (work/qa/engine3/long/s1025.state; JP reference: rom + same state, z2.png). Rulers
(work/qa/engine3/long/ex*.png, len*.png, built with `build.py --only 0xd14fbc --extra X.tsv`):
- description: 20 digits = 120 px per line (21st wraps); 5 lines inside the frame, a 6th draws past
  the bottom edge. **No paging.**
- **Byte buffer**: a 74-byte description draws fine, 80+ bytes (any line count) corrupts the whole
  screen (BG garbage, stays until the window closes). The name label corrupts at 24 bytes, is fine at
  12 ("Di Gi Charat"); exact limit not measured (Japanese labels use <= 19 bytes).
- fit.py: `detail20` = card-record ids that were `talk20` (35), `hard` (lines > 5 is a problem) and
  `max_bytes` 74. `--report`: 0 HARD (the "[Jamming]" header runs into the text in hard boxes;
  4 descriptions shortened in batch00.zzzfix.tsv), **20 BYTES problems** (75..127 bytes): the fix
  is engine work (find the window's 80-byte buffer and enlarge/relocate it), not cutting 40%.
- The full build with the 0xd14fbc English corrupts this window today (work/qa/engine3/long/ds.png).

Remaining `PAGES` (22): 3 bubble16 (the bubble pages by itself, measured), 15 card18 and 4 name12
from card records: their windows are not reached yet (card effect text in deck edit / card detail).
Japanese card18 effect texts already use up to 8 lines, so card18 is not a 6-line box.
