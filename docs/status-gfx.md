# Graphics status (graphics engineer, context handback 2026-12-19, session 2)

## Unlock tool (shared with engine)
`python3 tools/gfx/qa/unlock.py DEST [--rom R] [--then SCRIPT]`: cold boot, empty save, RAM flag writes
at the title (save mirror base 0x02002198: stage bitsets +0x776/+0x77E/+0x786, menu flags +0x7E7),
then a menu route. DEST: title menu game stage friends coll card shopcoll mini puchi party shop.
Writes DIR/DEST.st + .png. Minigames = Collection > ミニゲーム > ぷちゲーム / パーティゲーム.
Proof (JA ROM): work/gfx/proof/unlock_routes_ja.png.

## Done
- Pipeline: tools/gfx/mbm.py, gbacomp.py, insert.py (`apply(rom)` + CLI), test_codec.py, extract.py
  (all MBM -> work/gfx/ja/mbm, untracked; rerun it), redraw.py (JSON spec ops; new this session:
  `ellipse`, `diamond`, `fillto`, text `grady`/`gradsrc` (gradient from the original rows),
  `extrude`, per-glyph `colors` + `wave`, ttf `ttf:FILE:SIZE:SX:SY` scaling), gamefont.py,
  objlabels.py, peek.py, montage.py, reloc_test.py, tilebudget.py (tiles needed vs free per edit),
  zoom.py (JA|EN crops), objsheet.py (OBJ label JA|EN sheet).
- Captions 350/350 (captions.py). Message screens 4/4 (specs/screens.json). Name-card screens 12/12.
- Menu OBJ labels 37/37 pairs (tools/gfx/menulabels.py -> gfx/en/obj; clean oval rebuilt by voting
  over all labels' non-text pixels, per-label index roles, ROLE_FIX for 5 labels whose text hides
  the oval). Sheet work/gfx/sheets/obj_menu_en.png. F953A0 "?" kept (no Japanese).
- Victory/Defeat (specs/banners.json), result screens (specs/results.json: "Today's Rating",
  "Record So Far", "Shop Points"), stage select headers 4/4 (specs/stagesel.json, h5x10 to fit 13
  free tiles), minigame instruction screens 4/4 (tools/gfx/howto.py -> specs/howto.json),
  title logo 0xB36C60 + small logo 0x09CDE4 (specs/logo.json, logo_small.json).
- Runtime (cold boot, build/gfx_only.gba, 454 items, 43 relocated): work/gfx/proof/title.png
  (English logo), menu.png (English labels "Play Games", "New Game").

## Session 3 (2026-12-19)
- Logo ribbon: two lines in the new 5-row caps font (tools/gfx/tiny.py): "DEFEAT!" above the ribbon,
  "BLACK GEMA GEMA GANG" on it (specs/logo.json; tile budget ok: 124/125, 3 stray JA pixels cleared).
- Title START bell: raw OBJ 64x64 0xFA686C (OAM 123, bank 15, work/gfx/pal/title.pal),
  specs/titlestart.json.
- Card OBJ labels 39 + すすむ->NEXT (tools/gfx/cards.py, palette work/gfx/pal/card.pal = board,
  bank 15): navy banner MANAGER/TURBO/JOB/NUISANCE, outlined name, COST n. 7 blank stripe slots
  have no text. Flag: 客いれかえ drawn "CROWD SWAP" (script: Customer Swap) for width; 100万円 =
  "MILLION YEN". Sheet work/gfx/sheets/cards_en.png.
- Name-entry/choice buttons 32x16 (gfx/specs/buttons.json, bank 14, work/gfx/pal/name.pal):
  決める Done, もどる Back, カナ ABC (switches to the new Latin page), かな Kana, はい Yes, いいえ No.
  If the engine's mode cycle differs, change the text in buttons.json only.
- New tools: rawobj.py (extract any raw OBJ), pxdump.py, tiny.py; redraw.py "dir": "obj" specs and
  font "tiny".
- Runtime (cold boot, build/nyo_en.gba, build.py rc 0): work/gfx/proof/title_en.png,
  name_entry_en.png, board_cards_en.png, menus_en.png (menu, Collection>Profile cards, stage
  select, board).

## Session 4 (2026-12-19)
- `shop` blank frame: NOT a build bug. Route timing: English opening has more pages, the JA tap
  count landed on a fade. unlock.py now has per-build tap counts (`shop`, new `board` = day-1 card
  board with HUD); EN and JA compared shot by shot, same scenes in the same order.
- Done (cold-boot proof work/gfx/proof/board_hud_en.png, hud_status_label_en.png,
  stage_select_en.png, saving_en.png; build.py rc 0): board day counter "1 DAY" + 終了 "END"
  (specs/hud.json), status words above characters (4bpp HUD font 0xD81758, tools/gfx/font4.py,
  specs/hudwords.json: Touting/Selling/Tidying/Members/FAKE x/Guard), Bやめる/削除/並べ方 =
  Quit/Delete/Sort (specs/viewerbuttons.json), small UI 4/4 incl. セーブ中 "Saving"
  (specs/smallui.json). No text-font (MFM) slot touched.
- New tools: qa/oam.py, qa/objsrc.py, qa/poison.py, font4.py; redraw.py "dir": "font4".
- Engine handoff (strings, not art; docs/re/graphics.md): shop HUD "人" 0x1458CC, "%d人の",
  "ゲーマーズ<name>店", stage condition text, "よび+%d".. 0x143370.

## Session 5 (2026-12-19)
- Stage tiles 132 frames (tools/gfx/stagetiles.py; frame offset was off by 8 in the old note):
  BGG n, SHOP/ST. n, BEACH/HUT n, PIYOKO/n, DEJIKO/n, F stages; proof stage_tiles_en.png.
- Fukuwarai phrase cells 51 (tools/gfx/phrases.py): Save?, Play Again?, Pick a Character, nyo,
  Hurry Up and Pick, nyo, part labels; proof fukuwarai_en.png (cold boot, unlock.py party + taps).
- Titles list 0xB452A4 (tools/gfx/titles.py), あなたとの勝敗 strips 12 pairs (tools/gfx/anata.py,
  "W/L vs. You", strip = name card x16..111 y120..151). Neither seen at runtime yet.
- Logo 打 check: ribbon clean; floating ョー fragments inside the "2" removed (specs/logo.json).
- tools/gfx/sweep.py: contact sheets of every MBM without an EN redraw (798: 439 small, 116 mid,
  243 large) -> work/gfx/sheets/sweep/ + list.txt. build.py rc 0 (sha1 fdd9a89e..).

## Next (in order)
1. Sweep: small sheets s_00..09 read (findings in docs/re/graphics.md §Sweep: banner flag x3,
   0x0EA280 mark, 5 CG text thumbnails). Read sweep_m_00..02 and sweep_l_00..15 next, then redraw
   every Japanese-bearing image or list it as kept-with-reason.
2. Big banner glyph sheet 0xD7CBC4: wait for docs/re/graphics-banner.md (engine agent), else last.
3. Proof shots still missing: friend battle 0xACA74C, how-to, Victory/Defeat, result, caption,
   collection, minigame menu (unlock.py friends/mini/puchi/party/coll); titles list and W/L strip
   at runtime (find the screens).
4. Fukuwarai save-slot list 点/店長: check art vs font (qa/oam.py at that screen).
Tile budget: tilemapped images may not grow their tile count; run tools/gfx/tilebudget.py NAME
after every edit (insert.py fails loudly otherwise). Copy whole 8x8 cells for background repair so
tiles dedupe (see specs/stagesel.json).
