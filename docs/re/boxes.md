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

## Character/card detail window (`detail20`, `label60`; fixed, engine4)
Reached in the card phase: SELECT (mission goal banner), then A. Cold-boot route:
`tools/qa/cardphase_route.txt` (then `tap SEL 40`, `tap A 10`). Proof: work/qa/engine4/csheet.png
(Dejiko, pages 1/2 and 2/2), l8z.png (2-line label + Piyoko's 2-page description).
- **There is no byte buffer.** add_page 0x080414B0(obj, str) strlen/mallocs/strcpys each string.
  The old "80+ bytes corrupt" finding was a line count: the window draws with the **h5x10 font**
  (not h6x12, so the VWF hook did not apply), monospace 5 px, and wraps itself at
  `x + w > surface width`; the fitter wrapped for 120 px of 6x12 VWF, the engine re-wrapped to 6-7
  lines, and line 6+ draws past the text surface (bitmap 100x58 px at (72,6) inside the 176x72
  window; line = 10 px + spacing 2) into other memory.
- Draw loop 0x08051914: advance = measured width + [obj+0x18] (0 here); codes 0x0A newline,
  < 0x20 skipped, so **no colour** in this window ({cN} is dropped silently).
- Label surface 60x22 px (2 lines), same font.
- **Pager built in**: obj +0x5C holds up to 16 string pointers (+0x5A count, +0x58 index);
  0x0804155C: A/RIGHT next, LEFT back, A on the last page / B closes; "<-1/2->" drawn bottom-right
  when count > 1. Pages come from script 0 of the card record (short name, label, description,
  [ability text: dropped unless the card flag +0x8A is set]) and a stats page (0x0803CA3A).
- Fix: `tools/vwf.py` hook handles h5x10 too (ink width + 1, digits 5, space 3; glyphs moved to
  column 1: this blitter also drops column 0). `tools/pager.py` + `tools/asm/pager.asm` wrap
  add_page: a string with 0x0C bytes becomes one page per part. `fit.py`: context `font` h5x10,
  `px` 100, `pages`: one page if <= 4 lines (or 5 with a last line <= 60 px, clear of the
  indicator), else balanced pages of <= 4 lines joined by 0x0C. `label60`: px 60, 2 lines hard
  (mkboxes: the TEXT before a record's first description).
- `fit.py --report`: 0 problems; 15 of 35 descriptions/ability texts use 2 pages. The 4 shortened
  descriptions in batch00.zzzfix.tsv were removed (full reviewed English shown); the override
  file now only holds `0xd160cc:14 Rabi~en~\nRose` (label break at the name's own joint instead
  of the hard split "Rabi~en~Ros/e").

## Story bubbles: engine wrap only (engine9)
bubble16 has `"engine_wrap": true` (text/boxes.json, tools/mkboxes.py): fit.py measures but
inserts no line breaks; the renderer wraps at spaces for whatever bubble the scene opens.
fit.py's 96-px breaks had left orphans in the 84-px bubbles ("Keep playing / right / to the
end"). Same result in 108-px bubbles (same test: x + w + 12 > 108).

## Story bubbles are not all 108 px (engine8)
Some scenes open smaller bubbles (84-px surface, 3 lines; see engine.md "Dialogue renderer"); the
size comes from the bubble image, not from the text, so fit.py cannot know it per message. The
renderer now breaks at spaces itself (tools/bubblewrap.py), so fit.py keeps wrapping for 96 px and
the small bubbles re-wrap at word boundaries and page by themselves. Some story records are
classed wide24 by mkboxes (0xD1DD78, 0xD29A08: hand breaks at 12 full-width); harmless now.

## Card explanation window (`effect90`, engine7/8)
Deck edit, R on a card: 90x94 surface, h5x10, pages on 0x0C (tools/effpager.py) with "<-n/m->".
Every card seen from a cold boot in work/qa/engine8/cwall/sh*.png (progress.py deck --cards 5
--deckrow "" + cardwin.py --cards 54 --row-len 6): no overflow, no Japanese. The editor grid has
6 columns; with a full deck the cursor skips cards not in the deck (grey), so the tour empties
deck A. Card ids 37/43 are empty record slots and id 34 (TV Ad) freezes on R, in the Japanese ROM
too (forged save only).

## Results / money / points (engine7, engine9)
- **Bonus rows** ("Today's Rating" list, 0x0800B3FC callers 0xB660/0xB8BE): `%-12s%10s`
  (tools/money.py; the Japanese `%-8s  %10s` value ran past the panel). Values are full yen
  with commas ("8,000,000"), h5x10 grid cells 5 px.
- **Shop Points** (0x0800B9D4, value [obj+0xA0] in 10,000s, capped 999,999): drawn by the text
  grid class (0x08071310 set / 0x08071348 draw, vtable 0x08FBEAC4: fixed cells, diff-redraw
  against a second buffer) in font g12x16 (MFM 0xD823EC), 8 cells of 12 px. That grid draws
  only codes 0x20 and 0x30..0x3B of this font: ',' '.' '<' '=' drew nothing even with glyphs
  in their slots (engine9 poke test). tools/points.py + tools/asm/points.asm: always millions,
  `%d.%02dM` ("118.95M", max "9999.99M", "0.99M"; 0 -> "0") with '.' = code 0x3A and 'M' =
  0x3B; `points.glyphs()` copies the '.'/'M' bitmaps (slots 0x2E/0x3C, tools/gfx/g12x16.py)
  over the unused 万/億 slots after the graphics insert. Proof work/qa/engine9/points_c.png.
- **Profile card money** (0x080093A0): `3,000,000 yen`; 0 prints nothing (as in Japanese).
- **Manager Ranking score** (0x080524A4, mode 3): `3,000,000` then `%s` (no unit: the score
  sprite is 64 px; "300,000,000 pts" was cut after "p"); the list title names the unit.
- **Mission goals** (0x08090500 / 0x080900F4 / 0x080902F8): `Earn %s yen!`,
  `Earn %s yen a day, %d times!`.
- **Detail pager** (tools/pager.py, add_page 0x080414B0 hook at 0xFC1400): splits a string on
  0x0C into window pages, "<-1/2->" drawn by the game; fit.py context detail20 (100 px, 5 lines,
  last line <= 60 px beside the indicator) and effect90 (tools/effpager.py, 90 px, own
  indicator surface, sentence-end page breaks).

## Card window title (engine9)
The title bar ("Touting", "Helper:Gema") and the left column ("Manager / Cost 2") are text grids
(same class as Shop Points) in h5x10 with fixed 6-px cells, not the VWF drawer: ": " took two
cells ("Helper:  Gema"): glyphs are left-aligned in their cell, so a narrow ':' already leaves a
4-px gap and the space cell doubled it. Engine10: the text keeps "Helper: Gema" (right in the
VWF windows) and tools/gridcolon.py rewrites the grid set-string 0x08071310 in place (same 54
bytes) to drop a space that follows ':' in every grid. Seen: work/qa/engine10/tour/23_*.png.
A proportional grid would need the diff redraw reworked.

Remaining `PAGES` (22): 3 bubble16 (the bubble pages by itself, measured), 15 card18 and 4 name12
from card records: their windows are not reached yet (card effect text in deck edit / card detail).
Japanese card18 effect texts already use up to 8 lines, so card18 is not a 6-line box.
