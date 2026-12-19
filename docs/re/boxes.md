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

How the guesses are made: the Japanese authors broke lines by hand at the box width; mkboxes takes the
most common hand-broken line width per record (one hanging punctuation mark ignored) and snaps it to
12/16/18/20/24. Card records (0xD12000..0xD18FFF) hold several boxes, so each message is classed alone.
A wrong-but-narrower guess only wastes space; a wider guess lets the engine break mid-word. Card
screens (lines per box, whether they page) are not measured yet: see docs/status.md.
