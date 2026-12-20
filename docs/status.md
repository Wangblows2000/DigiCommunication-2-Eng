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

## Release blockers
- None open. The "chapter 24 crash" (item 3g) was a **QA-tool bug, not the build** (item 3h):
  `progress.win_tick` wrote 99,999,999 through stale stage pointers during story scenes and
  smashed a heap chunk header. Fixed in tools/qa/progress.py; ch23 -> 24 -> 25 -> 26 -> 27 play.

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
2b. **Done (engine6)**, cold-boot shots work/qa/engine6/u/: Manager Ranking "1. Gamers Broccoli
   Store / 300,000,000" (s_pc.png, mr3.png), profile card "Kai / Gamers / Rookie Manager /
   0W 0L" (nm/p2.png), list label "My Profile Card", Fukuwarai slots "--- pt / You" (fk3.png),
   mission goal banner (engine6/cp/c1.png), stage select (st/sheet*.png). New: ref/ui_manual.json
   (115 strings the scans missed: profile card, ranking rows + 30 store names, card-shop lines,
   store formats, 67 mission strings with digit heads that showed Japanese in stage select),
   38 lost tails restored (ui.zzzzfix.tsv), tools/codefix.py. docs/re/ui.md has all of it and
   the 22 kept-Japanese strings with reasons. **Not seen**: results bonus list (needs a stage
   clear) and profile-card money (value 0 prints nothing, as in Japanese).
2c. **Done**: word wrap in the drawer 0x08051914 (docs/re/engine.md "Word wrap"); stage select
   labels "Goal:" / "EX Goal:" so every stage fits 6 lines.
2d. Staff roll not reached (ending only); static check: 134 staff strings, widest 156 px of 240.
3. **Done (engine7)**: card explanation window (deck edit, R on a card). English effect text
   ran past the 90x94 surface and wrecked the screen: tools/effpager.py + tools/asm/effpager.asm
   page it on 0x0C, context effect90 (86 ids, mkboxes via tools/qa/cardtexts.py --ids,
   fit.py `sentence_pages`). Type labels: Turbo / Manager + "Cost %d", Nuisance + "Card"
   (ui:0x1453f0 / 0x145498 / 0x1454a0 in ref/ui_manual.json, uim.tsv; 0x1453fc "Manager").
   Shots work/qa/engine7/cw0..cw5 (tools/qa/cardwin.py tours).
3b. **Done (engine7)**: results "Today's Rating": bonus rows "%-12s%10s" (money.py; the value ran
   past the panel), Shop Points "118.95M" / "9.99B" / "990,000" (tools/points.py,
   tools/asm/points.asm; 8 fixed 12 px cells, so full digits cannot fit). Needs glyphs (For
   graphics). Shot work/qa/engine7/res/b4r.png (from res/s89.st, `tap A 90` x2, wait 900).
3c. **Debug warp: tools/qa/progress.py** (docstring = save layout). `progress.py DEST [--chapter N]
   [--stages] [--cards S] [--cardrow HEX] [--friend] [--cg] [--win] [--then FILE] --rom R --out D`;
   DEST title/menu/game/story/stage/coll/profile/cards/deck/mini/memories. `story --chapter 6 --win`
   + A every 90 frames reaches Victory (~74) and Today's Rating (90/91).
3d. **Engine8 done**: (a) all card explanation windows seen (`progress.py deck --cards 5
   --deckrow ""` + `cardwin.py cw --cards 54 --pages 4 --row-len 6`; work/qa/engine8/cwall/sh*.png):
   grid is 6 wide, ids 34/37/43 excluded (docs/re/boxes.md), deck route waits for the bubble.
   (b) default deck names "Deck A".."Deck E" (codefix 0x080279CA; were "Deck 0P..0T").
   (c) **dialogue renderer word wrap** (tools/bubblewrap.py): small story bubbles (84 px) broke
   mid-word ("Just leave me a|lone,"); now break at spaces (docs/re/engine.md). Story samples
   ch1/ch6/ch11 (work/qa/engine8/ch*/sheet.png) clean.
3e. **Engine9 done** (work/qa/engine9/, build c.gba sha1 80ddf09d):
   (a) story ch16/21/26/31/33 on the bubblewrap build (engine9/ch*/sheet.png): no clipping, no
   Japanese, names right; small bubbles showed orphans ("Keep playing / right / to the end"):
   bubble16 is now `engine_wrap` (fit.py inserts no breaks; docs/re/boxes.md).
   (b) **Shop Points "118.95M" on screen** (engine9/points_c.png): the results grid draws only
   codes 0x20/0x30..0x3B of g12x16, so '.'/'M' go into the 万/億 slots (points.glyphs after gfx).
   (c) "Helper:Gema" titles (grid font, fixed cells; batch00.zzzzzfix.tsv, reason in
   flags/engine.tsv). (d) tools/qa/tour_all.py OUTDIR [--rom] [--only] [--list]: 59 shots,
   17 cold-boot segments in parallel, sheet*.png (engine9/tour on b.gba).
   **Open from the tour (engine9/tour, look before fixing)**:
   - `in_stage()` ([0x03001150] game object) is true in story scenes too: segments board,
     results, credits mis-time (07-16 show story/shop, credits never reached; results loop in
     the shop goods prompt: A picks No and returns to it; needs START at the goods list). Find a
     real stage/phase flag (e.g. diff RAM between story bubble and card phase) and fix the
     `until` tests; then shoot HUD "0times" (ui:0x1458d0) and detail window.
   - opening: the name-entry test fires during the wipe in (02 is the wipe): wait ~150 frames
     after it, re-shoot "Kai".
   - title segment has no menu writes (main menu shows ??? items): use stages=True.
   - album with --cg still shows "????" (48-50); Manager Ranking 24/25 caught mid-scroll
     (wait longer); ranking score still has no unit ("pts" would be cut at 64 px: consider
     the results' "%d.%02dM" + " pts" in money.py ranking site 0x080524A4).
   - petit games 0-2: game over reached by waiting (32/37/42), results/ranking after it not
     yet looked at (33/38/43 in sheet_3.png).
   - staff roll still not reached.
3f. **Engine10** (work/qa/engine10/, final build f.gba sha1 3df8e3ba; full tour on c.gba in
   engine10/tour, sheet*.png, 75 shots, all segments rc=0):
   - tour_all.py: phase test = u8 [0x03000248], the current **BGM id** (0x20 story + final-battle
     board, 0x16 stage board, 0x29 victory/results, 0x1C shop, 0x04 staff roll, 0x03 menus);
     tests stage/nostage/scene=N/notscene=N, log prints the BGM trace and each shot's id.
     Name entry = fn 0x080478D9 at 0x02006268 **and** [0x0200626C]==0 (the yes/no choice before
     it has the same fn): "Kai" typed (02). Title uses stages=True (all menu items). Memories
     menu: "Memories" is the title, items Album/Music (cursor wraps); --cg bits +0x78E work
     (album thumbnails, CG view). Results: victory, card-get, Today's Rating "118.95M", shop.
   - **Staff roll reached** (tour 65-72): progress.py --win now also sets day [game+0x4C] to the
     goal's N for goal vtable 0x08FBC094 ("earn more than the rival in N days", ch35), so ch35
     ends, ending, credits in English.
   - "Helper: Gema": tools/gridcolon.py (+asm) rewrites grid set-string 0x08071310 in place to
     skip a space after ':'; text back to "Helper: Gema" (engine9 override removed). Seen tour/23.
   - "1 Gema Coins": all 23 coin lines -> "Gema Coins earned: $1" (batch00/07.zzzzzfix.tsv).
   - Story ch21/ch26 on the bubble-wrap build: clean (engine10/ch21, ch26/sheet*.png).
   - Album titles: all 48 cells fit (cut-off was the typewriter mid-line; wait 200 frames).
   **Open**:
   - Manager Ranking unit: "%s pts" draws "140,000,000 p": the value line is a ~72 px surface
     (JA "%10s点" = 12 cells); x = 0x1A - width at 0x08052532 (moving it left does not help).
     Needs millions like points.asm ("140M pts" / "%d.%02dM pts") at money.py's ranking site
     0x080524A4 (r5 = value / 10,000). Not done: ranking shows bare "140,000,000".
   - HUD "0times" (ui:0x1458d0): not on screen yet. Composer 0x0804F51C writes number then unit
     with no space ("3times"); units from getters 0x08090A88 (回, goal vtable 0x08FBC3B0),
     0x08090A04 (残り/日, vtable 0x08FBC388), 0x080908xx (人). Find a stage with those goal
     classes, look, then consider " times"/" ppl"/" days" units.
   - Post-stage shop HUD rows "2(  2)" / "¥1,000(  +0)" (tour/19): gaps look odd; JP tour of
     ch6 never wins by A-mash (JP gets stuck in a card-explanation loop), compare needed.
   - W/L composer 0x0807FA6C: state fn 0x080072CC is in the link-battle state table 0x08095380
     (none of its states run in a single-player stage end; Play with Friends > Battle waits for
     a link partner): not reachable with one emulator.
   - "Ranking 位/億/万 still Japanese": ROM scan finds no live format with 位; 億/万 formats are
     all bypassed (money.py). Need the screen name from graphics to look further.
   - Minigame results: petit 0 game over -> A restarts (no results screen); 1/2 not over in 2 min.
3g. **Engine11** (work/qa/engine11/; a.gba = ranking build, b.gba = + " times"):
   - **Manager Ranking "140M pts"** (done, engine11/rank/rk.png): ranking site 0x080524A4 moved from
     money.py to points.py/points.asm `rank` ("%dM pts", "%d.%dM pts", "%d.%02dM pts", below 1M
     "%d0,000 pts"); right-aligned, fits. points hook moved to 0xFC1F00..0xFC2100 (288 bytes;
     0xFC1D00..0xFC1E00 now unused), build.py FREE starts 0xFC2100.
   - HUD unit ui:0x1458d0 -> " times" (uix.zzzzzfix.tsv, reason in flags/engine.tsv). **Not yet seen
     on screen** (built into b.gba only).
   - **Story position 24 black screen = REAL English bug** (release blocker, below). The direct
     warp (progress.py story --chapter 24/25) goes black in Japanese too (warp artifact: chapter 22
     works, 24/25 do not; leave them out of warp tours). Natural route reproduces it in English
     only: `progress.py story --chapter 23 --win` + work/qa/engine11/ch/n23e.txt (stage, then shop),
     then the shop exit (engine11/c24/route.txt: START, wait, A, LEFT, A = sell goods Yes; START =
     Done; B = Quit, A, LEFT, A), then mash A: ch24 story plays to "Gaba gaba gaba!?" and the next
     scene load (Japanese: Rikku "ピヨコラさま…あなたはワガママすぎたのです…", record 0xd277c8, then
     the stage) crashes: the task list runner 0x0805CD04 calls a node with a garbage vtable
     (heap corrupted; wild pc, lr 0x0805CD27). Japanese ROM loaded with the English state does not
     crash. Bisect (KEEP overrides via --extra, scratch scripts): the crash goes away only when
     **both** mission strings ui:0xd5587c "10,000,000 yen" (JA "1000万円", 8 bytes) and ui:0xd55885
     "Earn!" (JA "かせげ！") stay Japanese; either one English still crashes. Readers: 0x0805745C /
     0x08057464 (mission [+4]->[+0x20]->[+8]/[+0xC]), drawn by 0x080528E6.. on the mission card
     (surface 128 px wide, x = (w - 6*strlen)/2 = 22, so not a negative x; a clamp did not help,
     removed). Drawer 0x080529B0 draws the string 5 times outlined via 0x080703A8 with font object
     r1 (0x02008A30 at that point). Next: watch what 0x080703A8 writes for ASCII in that font
     (glyph lookup of non-SJIS bytes?) or which other code copies these two strings (e.g. into a
     fixed heap buffer sized from the Japanese length); compare with chapter 6's card
     ("3,000,000 yen"/"Earn!", which works). States: engine11/ch/sh8/s18.st (2 taps before the
     crash; load it on any build: tools/qa/runst.py ROM STATE OUT SCRIPT).
   - New helpers: tools/qa/runst.py (gbarun script from a savestate: win/bgm/until/r32),
     tools/qa/recsizes.py (record payload sizes JA vs build).
   - Not done this run: post-stage shop HUD JA comparison (item 3), minigame results (4), full
     tour_all review (5). The shop flow above (sell prompt LEFT = Yes, START = Done, B = Quit)
     is what the results segment of tour_all.py needs to leave the shop.
3h. **Engine12** (work/qa/engine12/): **the 3g "crash" was the QA tool.** `win_tick` (progress.py,
   runst.py `win`, tour_all.py, gfx/qa/lose.py) wrote money through [0x03001150]->[+0x38]+0x8C
   whenever the pointers were in EWRAM. They stay set after a stage ends; in ch24's story the old
   player chunk is freed and reused, so the write put 0x05F5E0FF into the next chunk's size field
   (0x020065C4 in sh8/s10); a later free binned a 100 MB "chunk", malloc(0x1000) for an RL
   decompress (svc 0x14 at 0x08074000) handed out 0x020065B8 over live task nodes, and the task
   runner 0x0805CD04 jumped into pixel data. Mission strings only shifted the heap layout (why
   the bisect pointed at them and why Japanese "worked"). Traced with gbadbg watch/bp: DMA and
   bus writes (w32) are invisible to watchpoints, so watch the allocator, not the victim.
   - Fix: progress.live_chunk/live_player: write only when the game object is an in-use heap
     chunk and the player is an in-use 0x1C0-byte chunk (else no-op). lose.py uses it too.
   - Proof (b.gba = HEAD strings): from sh8 states without `win` ticks, ch24 plays past "Gaba
     gaba gaba!?" into the deck edit (engine12/nowin/sheet.png, from c24/s23.st); with the fixed tick,
     cold boot ch23 -> stage -> shop -> ch24 story -> deck (41/40: B drops the extra card, START,
     A) -> stage -> profile prompt (LEFT, A) -> menu; reset + Continue -> ch25 -> 26 -> 27:
     engine12/c24b/sheet*.png, c25/sheet.png, c25e-f, c26, c27/sheet.png. HEAD build
     (sha1 069c7b17) cold boot: engine12/cold/sheet.png (ch23 -> ch25 deck), cold22/sheet.png.
     Route file: engine12/cold/then.txt (progress.py story --chapter 23 --win --then it).
   - The mission strings stay English; nothing in the mission-card code copies or parses them
     (reads: strlen + glyph draw at 0x080528E6.., only).
   - Still a warp artifact: progress.py story --chapter 24/25 is black with or without --win (JA
     too). Reach 24+ by the natural route above.
   - Shop HUD "0(  2)" / "¥1,000(  +0)": JA draws the same fixed-width "%d(%3d)"-style padding
     ("4(" then spaces, n23j_30 vs n23e_24 in engine11/ch); left as is.
   - Working tree build fails on the graphics agent's uncommitted WIP (gfx/en/mbm/009cde4_240x56
     "out of tiles"); HEAD builds (clean worktree, 39 s).
3i. **Final QA 16** (2026-12-20, work/qa/final16/, git-ignored):
   - START bell (gfx/en/obj/FA686C_64x64.png, tools/gfx/startfix.py): A and R redrawn with 2-px
     strokes and 3x3 white counters, top band colour 4 (5 was almost the outline white, so the
     A's apex vanished and it read "H"). 30 cold-boot frames of the pulse, zoomed:
     work/gfx/sheets/f15/start_frames3.png, reads START on every frame. Fixes the "STAKT" R and
     the tiny A counter.
   - Card FORGET-FUL: kept. "FORGETFUL" is 31 px in tinyc (35 in tiny); the frame holds 26 px,
     so no unhyphenated one-line fit; the hyphen sits at the syllable break.
   - Card-get line: '"Slacking" is Manager Card that ... day off., nyo!' -> '"$1" is a $3, nyo!'
     (rec.zzzfix.tsv, rec:015-023) and the 42 short "X Card that ..." descriptions lose their final
     period (batch00.zzzzzzfix.tsv); reasons in flags. Seen: t2/14-15.
   - Default shop names "Shop 0P".."Shop 0T" -> "Shop A".."Shop E": codefix 0x08027D1A (same code
     as the deck names) + ui:0x11a7d0 "A" (uix.zzzzzfix.tsv). Seen: sc/v1.png, v3.png.
   - tour_all.py board segment: the stage BGM starts on the two store overviews; now mashes A
     through them (board shots 07-11 were overview/fade frames).
   - Checked on the final build (cold boot / fresh warps): full tour_all (tour3, 70 shots, all
     segments rc 0), story ch11/16/21/26/33 (storyshots.sh; ch11-33 story + ch11 stage), stage
     select all 40 stage texts (st/, s5.png), Fukuwarai saved data "01 --- --- pt / You" (fk/),
     Petit Games ranking "4004 pts" + how-to (rk/), Manager Ranking "140M pts" rows, Today's
     Rating "118.95M", deck/shop lists, card windows, album, sound test, credits. No Japanese, no
     overflow, no garbled glyphs, glossary names right (Ky, Rik, Lady Pyocola, Big Sis Akari, Black
     Gema Gema Gang).
   - Not reached: HUD " times" unit (no stage goal tried uses the 回 getter; money/customers/days
     only: "ppl" unit seen), Nuisance Card played on the board (story decks ignore --deckrow),
     minigame results beyond game over (A restarts; ranking list seen instead).
   - New helpers: tools/qa/storyshots.sh (chapter shot run), tools/qa/showcase.py (20 showcase
     PNGs to work/showcase/, git-ignored).
   - Final build (plain `python3 tools/build.py`): build/nyo_en.gba sha1 6806e90cce41d590a5964dae3035ca6b36946467,
     rc 0, ui problems 0, 0 lines Japanese; cold-boot tour3 17/17 segments rc 0.
4. **Done**: Latin name "Kai" typed (nm/n1.png), saved (EEPROM, bytes reversed per 8-byte block:
   "iaK"), cold boot > Continue resumes the card phase (nm/q1.png), profile card shows Kai (p2.png).
5. Minigames (engine6/u/pg, fw): Petit Games menus, ranking ("80 pts"), Pocket Ring Ring /
   Aerial Acrobatics / Cherry Blossoms HUDs, Fukuwarai how-to and play: no Japanese seen. Results
   screens not reached (games run past 50 s of mashing). **Graphics**: Fukuwarai "Pick a
   Character, nyo" phrase strip is cut at the screen edge ("Pick a Charac", fw/f1.png); deck/shop
   list START button still shows kana; Cards & Shop bubble 3rd line clipped (u/shopcoll.png).
6. Colour: no window seen draws {cN} (recorded in docs/re/engine.md "Colour"); markup is harmless.
   Remaining check: card effect window (item 3).
7. emu.py --smoke needs Mesen (not installed); gbarun tours are the smoke for now.

## For engine (from graphics, 2026-12-20) — all three fixed in engine6 (item 2b)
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
- (2026-12-20, open) Collection > Cards & Shop bubble: third line "friends, nyo" is font text and is
  covered by the selected menu label sprite (work/qa/engine6/u/shopcoll.png). The bubble has room
  for two lines above the label row: shorten or rewrap that line to two lines (not art).
- Not a bug: Fukuwarai "Pick a Character, nyo" is a right-to-left marquee in Japanese too
  (work/gfx/proof/fukuwarai_marquee_ja_en.png); single frames catch it cut at the edge.

## For graphics (from engine, 2026-12-20)
- Results Shop Points (tools/points.py): font g12x16 (MFM 0xD823EC, 12x16 fixed cells) now gets
  ',' 0x2C, '.' 0x2E, 'M' 0x3C, 'B' 0x3D: all four slots are blank, so "118.95M" shows as
  "118 95". Draw them like the digits (white fill, dark outline). 億 0x3B / 万 0x3A unused there now.
- Deck editor still shows Japanese art: 仕事 / おジャマ / ターボ / 店長 tabs, A入れる, B出す, 説明,
  SELECT一覧 (work/qa/engine7/cw0/deck.png).
