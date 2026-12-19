# Engine status (RE / insertion)

## Done
- `tools/codec.py`: LZ77 / Huffman(4/8, nested over LZ77/RLE) / RLE decode+encode, MCM parsing;
  `tests/test_identity.py [--all]` (all 3,655 sections round-trip).
- Script bytecode decoded (`tools/script.py`, docs/re/engine.md): DSC directories + op table; variable-length
  messages with switch targets remapped; op 9 inline choice lists (profile record 0xD2F428).
- `tools/build.py`: hash check, `~` glyph, VWF (`tools/vwf.py`), English (tlcheck merge rules; sets
  batch*, engine) + recovered messages, colour carry (`tools/colour.py`), pixel word-wrap (`tools/fit.py`,
  `text/boxes.json`), re-encode, in place or whole-MCM relocation, UI strings (`tools/ui.py`), graphics
  hook (`--no-gfx` skips it: tools/gfx/insert.py currently fails "MBM 0xB36C60 out of tiles", other agent).
- **0 script lines left Japanese** (was 138): `work/tl/out/engine.tsv` (source `work/tl/engine.ja.tsv`,
  notes `work/tl/flags/engine.tsv`): colour tutorial 0xD31D54 (32), half-width-kana card labels,
  dot-only lines, profile record 0xD2F428 (17 + 2 choice lists). All engine-written, flagged for review.
- **VWF** in the 6x12 half-width font (docs/re/fonts.md §VWF): story bubble ~19 letters/line (was 16);
  pages over 6 lines: 22 (was 95+ card lines). Proof work/qa/engine2/vwf/ (cold boot tour, readable).
- Tools: `untl.py` (TEXT op dump with controls), `ctx.py` (line + neighbours JP/EN), `cmpscan.py`,
  `qa/swapdsc.py` (debug warp: run any script record in the opening slot from a cold boot).

## Next / open (in order)
1. Colour: markup is in the ROM but no window seen so far draws colour (story bubble, shop Gema box,
   tutorial-in-opening-slot all ignore it, even for Japanese). Reach the real tutorial window /
   card-detail (SELECT on a card in battle; tour stalls at the "Did you understand?" choice after
   tools/qa/engine_tour.txt + `mash A 50` — choose with UP/DOWN first) and screenshot.
2. 0xD2F428 profile lines + choices not yet seen in game (profile / erase-data menu).
3. UI: 39 strings over their slot with no pointer (build prints `UI OVERFLOW`): mission titles and
   conditions 0xD3xxxx..0xD7xxxx sit inside mission records (find their loader: likely an offset table
   inside the record, not 0x08 pointers); 0x11A966 / 0x14586A are fragments of composed strings.
   ui:0x9679c / 0x967ec / 0xd61b04 "changed by an earlier step" (overlap with a rebuilt record).
   Font per UI string not mapped; with the VWF the 6x12 ones are narrower.
4. Box guesses (card18, talk20, name12, wide24 for the real tutorial window) still unmeasured; with
   pixel widths re-run `python3 tools/fit.py --report` after measuring.
5. Name entry Latin alphabet (ref/kor_tools/upstream_snapshot/gba_nameentry_*.py tables).
6. Minigame route from the title ("Play games" menu) not found yet.
