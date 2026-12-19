# Engine status (RE / insertion)

## Done
- `tools/codec.py`: LZ77 / Huffman(4/8, nested over LZ77/RLE) / RLE decode+encode, MCM parsing;
  `tests/test_identity.py [--all]` (all 3,655 sections round-trip).
- Script bytecode decoded (`tools/script.py`, docs/re/engine.md): DSC directories + op table; variable-length
  messages with switch targets remapped. No fixed slots needed.
- `tools/build.py`: hash check, `~` glyph, English (tlcheck merge rules) + recovered messages, word-wrap
  (`tools/fit.py`, `text/boxes.json` from `tools/mkboxes.py`), re-encode with the record's codec pair,
  in place or whole-MCM relocation (DSC repointed), UI strings (`tools/ui.py` from `text/ja/ui.json`),
  graphics hook `tools/gfx/insert.py apply(rom)`, 32 MiB pad only if used. `--marker`, `--extra TSV`
  (test overrides; `RAW:` prefix skips wrapping), `--only REC`.
- Emulator: `tools/gbarun/gbadbg` (watchpoints/breakpoints; build with tools/gbarun/build_dbg.sh).
- Proof: `tools/qa/engine_tour.txt` -> work/qa/engine/ (cold boot: story bubble, choice + branch, name
  entry, title menu, shop battle bubbles/board). Map header UI strings render in English.

## Next / open
1. **Minigame not reached** in the tour (title "ゲームであそぶ" menu path / collection not found yet).
   Minigame scripts 0xD60830..0xD7C3D4 are rebuilt and relocated; untested in game.
2. Card screens (job/manager/goods cards) not measured: card18/talk20/name12 widths and lines per box are
   guesses from Japanese line breaks; 95 card lines exceed 6 lines (`fit.py --report`).
3. UI: 39 strings longer than their slot have no pointer (mission titles/conditions in 0xD3xxxx..0xD7xxxx,
   shelf labels): shorten, or find their table (`build.py` prints `UI OVERFLOW`). ui:0xD61B04 sits inside a
   script record (rebuilt separately) and is skipped. Font per UI string not mapped.
4. Untranslated: 138 script TEXT ops left Japanese (build/build_report.json `untranslated`): tutorial
   0xD31D54 lines with colour codes, profile-card record 0xD2F428 (other interpreter, same-length only),
   dot-only lines. Colour codes 0x01-0x07/0x1A are dropped from translated lines.
5. Name entry is Japanese kana (8 full-width); `$0` budget 10 cells. An ASCII name entry needs the
   name-entry grid and its buttons (see ref/kor_tools/upstream_snapshot/gba_nameentry_*.py for the tables).
6. Optional VWF (6 px fixed now, 16 chars per bubble line).
