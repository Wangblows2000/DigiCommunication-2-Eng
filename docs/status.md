# Engine status (RE / insertion)

## Done
- `tools/codec.py`: LZ77 / Huffman(4/8, nested over LZ77/RLE) / RLE decode+encode, MCM parsing;
  `tests/test_identity.py [--all]` (all 3,655 sections round-trip).
- Script bytecode decoded (`tools/script.py`, docs/re/engine.md): DSC directories + op table; variable-length
  messages with switch targets remapped; op 9 inline choice lists (profile record 0xD2F428).
- `tools/build.py`: hash check, `~` glyph, VWF (`tools/vwf.py`), Latin name entry (`tools/nameentry.py`),
  English + recovered messages, colour carry, pixel word-wrap (`tools/fit.py`, `text/boxes.json`),
  re-encode, relocation, UI strings (`tools/ui.py`), graphics (`tools/gfx/insert.py`, now succeeds:
  full build 32 MiB, boots and plays the opening/shop tour, work/qa/engine3/gfxsmoke/sheet.png).
- 0 script lines left Japanese; VWF in the 6x12 font (docs/re/fonts.md).
- **UI strings: 0 problems** (was 39 + 1). docs/re/ui.md: ptrscan's MCM-range bug hid the mission
  pointer tables; split strings relocated from their real start; 7 whole-string lines + 2 indents in
  work/tl/out/ui.zzzfix.tsv. Mission goal banner seen in English (work/qa/engine3/long/x_SEL.png).
- **Latin name entry** (tools/nameentry.py + tools/asm/nameentry.asm, armips): grid A-Z a-z 0-9 and
  ASCII punctuation, ★♪・ー, a row of spaces; stored as 1 byte each (VWF in dialogue), cap 10 bytes;
  L toggles to the original kana grid (katakana); delete handles 1- and 2-byte characters.
  Proof: work/qa/engine3/name/n05_zoom.png, qsheet.png (toggle, button "ABC"/"Kana" from gfx),
  ksheet.png ("Kai" in the farewell dialogue).
- **"Did you understand?" stall**: the choice needs LEFT (yes) / RIGHT (no) before A.
  tools/qa/battle_tour.txt; work/qa/engine3/t1/ksheet.png, battle/bsheet.png.
- **Detail window measured** (docs/re/boxes.md `detail20`): 120 px x 5 lines, no paging, ~74-byte buffer.

## Next / open (in order)
1. **Bug: character detail window corrupts the screen** (SELECT, A in the card phase; 0xd14fbc etc.):
   its text buffer holds ~74-79 bytes; 20 English descriptions are 75..127 bytes
   (`python3 tools/fit.py --report | grep BYTES`). Find the buffer (gbadbg `watch` on the window's
   text copy after SELECT+A from work/qa/engine3/long/s1025.state; JP shot z2.png) and enlarge or
   relocate it; name label limit too (12 bytes ok, 24 corrupts). Only shorten if impossible.
2. Card effect windows (card18, 15 PAGES; name12, 4 PAGES) not reached: deck edit (unlock.py
   `friends`, Edit deck) or card detail. Japanese effect texts use up to 8 lines.
3. Profile card / resume (record 0xD2F428: name, birthday, food... via name entry) not seen: find it
   (unlock.py `card`: the list is a carousel, items Profile Cards / Card Trade / View Cards /
   Manager Ranking / DigiComm trade). Check the Latin name there and the NG-word check ("What's $0").
4. Minigames: unlock.py `mini` reaches Minigames / Petit Games / Party Games (work/qa/engine3/unlock/
   s1.png); instruction/HUD shots of each game not taken yet.
5. Colour: the detail window (Japanese) is the next candidate for a colour-drawing window; once item 1
   is fixed, check {cN} there and on the tutorial page records.
6. Font per UI string still unmapped except the screens listed in docs/re/ui.md.
7. emu.py --smoke needs Mesen (not installed); gbarun tours are the smoke for now.
