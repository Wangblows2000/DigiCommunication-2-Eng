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
- **Detail window fixed** (engine4, docs/re/boxes.md): no byte buffer; it draws in h5x10 on a
  100x58 surface and line 6+ corrupted memory. VWF now covers h5x10; `tools/pager.py` splits
  descriptions on 0x0C into the window's own pages ("<-1/2->"); label60 for its name label.
  `fit.py --report` exits 0; the 4 shortened descriptions are back to the reviewed English.
  Proof from cold boot (`tools/qa/cardphase_route.txt`): work/qa/engine4/csheet.png, l8z.png.
  The detail window skips codes < 0x20: **no colour there** ({cN} dropped silently).
- **Raw SJIS sweep** (`tools/sjisscan.py` -> ref/ui_extra.json, merged by `tools/ptrscan.py`):
  413 pointered strings ref/ui_strings.json missed (ui.json 391 -> 804 entries, old entries
  unchanged). Includes the graphics agent's finds: shop HUD 人/回/残り/日 (0x1458CC..), よび+%d
  (0x143370..), ゲーマーズ%s店 and the other store-name formats (0xAB23B4..), stage-select
  `『%-s』\n勝利条件：%-s\nEX勝利条件：%-s` (0x94E04), deck/shop menus (0x11A69C..), goods names
  (0xAB2A90..), dolls/abilities (0xAB3044..), staff/cast lines (0x9634C..), mission store names
  and goals in every mission record (ゲーマーズ x51, ブラックゲーマーズ x44, "300万円かせぐ",
  "かせげ！" ...). The build keeps them Japanese ("kept Japanese 432") until English exists.

## Build dependencies (item 6)
`python3 tools/build.py` needs only: rom/ (hash-checked), Python 3 + Pillow (gfx insert), and
**armips on PATH** (`shutil.which("armips")` in tools/nameentry.py and tools/pager.py; here
/usr/local/bin/armips v0.11.0). Nothing else outside the repo. QA only: tools/gbarun/{gbarun,gbadbg}
are built by tools/gbarun/build.sh against an mGBA source tree (`MGBA=`, default /home/user/mgba).

## Next / open (in order)
1. **Translate the 413 swept strings** (text/ja/ui.json entries not in ref; list: `python3 -X utf8
   tools/sjisscan.py`) into work/tl/out/ui.engine.tsv (id `ui:0x...`), flag each in
   work/tl/flags/engine.tsv, glossary spellings (Gamers, Black Gamers, Orthodox Gamers...). Check
   each new string's font/limit (most are relocated by pointer; mission tables may need `head`
   handling like ui.zzzfix). Then build, `ui strings ... problems 0`, look at stage select (unlock.py
   `stage`), shop HUD, deck edit (`friends`), staff roll.
2. **Banner 0xD7CBC4: engine done (engine5)**, docs/re/graphics-banner.md. tools/banner.py replaces
   the composer (ASCII + per-char column/width table) and the text builder: "3,000,000 YEN"/"TO GO",
   "300 PEOPLE"/"TO GO", "BANKRUPT"/"IN n DAYS", "SUDDEN"/"DEATH". Seen on screen with old glyph
   fragments at the right places (work/qa/engine5/banner/gsheet.png, final.png). **Graphics agent:**
   draw A-Z (cols 20-45, 8x32), `,!-.?+` (cols 46-51), W/L in old 勝/敗 cells (cols 52-55).
   Win/loss composer 0x0807FA6C (勝/敗) not patched. Next engine run: re-shoot the banner once the
   new sheet is in.
2b. **Money formats (engine5)**: tools/money.py, docs/re/engine.md "Numbers": results bonus list,
   profile card, ranking mode 3, mission-goal formats 0x14581C / 0x14582C now print full yen with
   commas. Built and booted (work/qa/engine5/b8.gba); **not yet seen on screen**: check Manager
   Ranking (should read "290,000,000 pt") and profile card money (routes in "For engine" below).
   Still Japanese: "%6d勝%6d敗" 0x95588 (profile card, not in ui.json; needs a ui override or a
   money.py-style repoint, pointer near 0x9400).
2c. **Stage select wraps "Earn 3,000,|000 yen"** mid-word (engine wrap). tools/wordwrap.py is WIP and
   NOT applied (docs/re/engine.md "Word wrap"). Workaround if it stays: translator puts `\n` after
   "Win Condition:" in ui:0x94e04.
2d. uix.tsv is in: build says `ui strings ... kept Japanese 21, problems 0` (no UI OVERFLOW).
   Credits / mission-goal spot checks still to do (item 7 of the engine5 brief).
3. Card effect windows (card18, 15 PAGES; name12, 4 PAGES) not reached: deck edit (unlock.py
   `friends`, Edit deck) or card detail. Japanese effect texts use up to 8 lines. If they use the
   same add_page pager (0x080414B0 callers 0x0803C9D8/0x0803CA3A only), 0x0C paging is ready.
4. Profile card / resume (record 0xD2F428) with a Latin name; save, cold boot, load round trip.
5. Minigames: unlock.py `mini`; instruction/HUD/results shots per game; list leftovers here.
6. Colour: no window seen draws {cN} (recorded in docs/re/engine.md "Colour"); markup is harmless.
   Remaining check: card effect window (item 3).
7. emu.py --smoke needs Mesen (not installed); gbarun tours are the smoke for now.

## For engine (from graphics, 2026-12-20)
- Fukuwarai save-slot list (Fukuwarai > View Saved Data; unlock.py party + A, DOWN x2, A): font
  strings, not art. 点 = ui:0x15d678 "%10d点" (ptrs 0x524a0 0x52630) and ui:0x15d690 "%10s点"
  (ptr 0x52504); 店長 = ui:0xfc314 shows clipped as "Mana" (cell too narrow for "Manager").
  Proof work/gfx/proof/fukuwarai_saves_en.png.
- Manager Ranking (Collection > Profile Cards > Manager Ranking): rows still show 位, 億/万, and
  store names パプリカ / ブロッコリー / カリフラワー / トマト / キャロット ("20位 Gamers パプリカ Store",
  "2億9000万 pt"). Proof work/gfx/proof/ranking_en.png.
- Profile card view (Collection > Profile Cards > View Cards > A): "Total W/L  0勝  0敗" is font text
  drawn into OBJ VRAM (oam.py: no ROM source) from SJIS "%6d勝%6d敗" at ROM 0x95588 (not in
  text/ja/ui.json); name row "A店長" = player name + 店長. Proof work/gfx/proof/profile_card_en.png.
