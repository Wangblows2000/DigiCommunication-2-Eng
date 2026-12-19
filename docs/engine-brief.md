# Engine / insertion brief (RE agent)

Goal: `python3 tools/build.py` turns the Japanese ROM plus English text into `build/nyo_en.gba`,
with every message drawn legibly in English, fitted to its box, with no crash or garbling.

## Inputs
- Original ROM (read only, never modify, never commit): `rom/DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba`
  SHA-1 177a4d01a88a512cbc8dc5927b55999169359bbc. 16 MiB.
- Japanese text with stable ids: `text/ja/messages.json` (id = `<record mcm offset hex>:<header>`).
- English: `work/tl/out/batchNN*.tsv` (`id<TAB>text`, `\n` escaped), being written now by translators.
  Unbroken English; `\n` only for intended breaks. Do not edit these files.
- Korean project (MIT, TAMTAMQ) for technical reference only: `ref/KOR_STATUS.md` (Korean; read in parts),
  `ref/kor_tools/` (gba_text_extract.py, gba_message_stream.py, gba_build.py, mbm.py, name entry tools),
  `ref/messages.json` (record list with compression/sizes), `ref/build_invariants.json`, `ref/ui_strings.json`.
  The modules gba_lz77_encode / gba_huffman_encode / gba_font_patch are missing: reimplement.
  Known facts there: font table 0xDA8DE8..0xDD514A, 6,965 entries x 26 bytes (SJIS code u16 BE + 12 rows u16
  1bpp); a separate 10x10 font and 8x8 MFM fonts (e.g. 0xDD6808, 0xDA8DD4); records re-compressed in their
  original pipeline (lz77 / huffman4 / huffman8 / nested Huffman-over-LZ77), relocated with self-pointer
  update if they grow; free tail 0xFC0000..0xFDC000; record 0xD303FC has choice control data that depends on
  absolute offsets (fixed-slot insertion); half-width space (0x20) renders ~5px, other half-width chars render
  as tofu; boxes wrap by pixel width and page automatically after 6 lines.
- Project 1 (same engine family, finished English patch): /home/user/di-gi-charat-digicommunication-eng.
  Half-width fonts there: `tools/mfmfont.py` FONTS (h6x12 at 0x11AC48, h5x10 at 0x158798, h4x8 at 0x12F3F8 of
  that project's ROM `DiGi Charat - DigiCommunication (J) [!].gba`), `tools/gfont.py`. Emulator harness:
  `tools/gbarun/` (copied here; `bash tools/gbarun/build.sh` links /home/user/mgba/build/libmgba.a; addresses
  need a 0x prefix). The translate-retro-game skill's tools: path in
  /home/user/di-gi-charat-digicommunication-eng/work/skillpath.

## Chosen approach (change only with evidence, and record why in docs/re/)
Digraph glyphs: English letters are drawn two per full-width 12px cell, 6px each, using the h6x12 half-width
font (h5x10 for the 10x10 font, h4x8 for 8x8). Each distinct letter pair used by the script gets an unused
kanji cell (never a cell any Japanese string still left in the ROM uses). Spaces live inside pairs. A build-time
fitter word-wraps each message to its box width (2 x cells per line) and inserts `\n`, so the engine never
wraps mid-word. If a proper VWF in ARM code is clearly feasible and better, you may do that instead.

## Deliverables (in order)
1. `tools/codec.py`: LZ77 + Huffman decode/encode, MCM record parsing. Test: identity rebuild (decode then
   re-encode every record; rebuilt ROM with unchanged text is byte-identical, or every record decodes to the
   same bytes when re-encoded block differs) — `tests/test_identity.py`.
2. `docs/re/`: record format, message stream, control bytes, font tables (all of them, which screens use which),
   box widths in cells and lines per page for each text context (measured in the emulator with screenshots
   under work/qa/boxes/), dynamic substitutions ($0..$4, %s, %d, player name), free space, choice/fixed-slot records.
3. `tools/build.py`: merge English, fit, encode digraphs, patch fonts, re-insert records (relocate if larger;
   ROM may grow to 32 MiB if the tail is not enough), write `build/nyo_en.gba`; lines with no English yet stay
   Japanese. Run `tools/check_rom.py`-style original-hash check first. Fail loudly on any overflow.
   Also `tools/fit.py` exposes the per-id box width so translators/reviewers can see overflow (`--report`).
4. Proof: boot `build/nyo_en.gba` in gbarun cold; reach the first story dialogue, a shop/management screen,
   a choice menu, and one minigame; save screenshots to work/qa/engine/ and look at them. English readable,
   word-wrapped, no tofu, choices still work, game does not hang.
5. Report the uncovered text: `ref/ui_strings.json` raw fixed-slot strings (393), recovered messages
   (`ref/recovered_messages_ko.json` keys are Japanese), name entry. For fixed slots: find each string's
   pointer(s) (tools/ptrscan style) so an English string longer than the slot can be relocated; write
   `text/ja/ui.json` with id, offset, byte limit, pointer list, and which font draws it.

## Rules
- Never write to rom/. Never commit ROMs, saves or states (.gitignore covers them).
- Write files with Write/Edit; no heredoc, `sed -i` or `python -c` file rewrites (a guard blocks them).
- Commit your tools/docs/tests to git (identity Claude <noreply@anthropic.com>) with message trailer:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01CJyDhXwiPMwcyzxi1cCJGJ
  Do not push; do not touch work/tl/ or text/en/.
- At ~150k context: write docs/status.md (done, next, open problems), commit, and hand back.
