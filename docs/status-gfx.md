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

## Next (in order)
1. Big banner glyph sheet 0xD7CBC4 (あと300万円 / あと300人 / 破産まで / サドンデス): needs the
   composing code found (gbadbg bp on the glyph blit) so "3,000,000 yen to go" can be drawn;
   a glyph swap cannot write out 万.
2. Stage tiles 0xF6FCB0 (43 stages x 4 frames, docs/re/graphics.md): read each name zoomed
   (ブラゲマ n, 商店街 n = Shopping Street n, ..), redraw all frames (tiny caps fits 26 px).
3. Fukuwarai labels (unlock.py party; find with qa/oam.py + qa/objsrc.py).
4. Titles list 0xB452A4 (96x320), あなたとの/勝敗 fragments 0xAE9BE4..0xAEF480 (24), 16x16 phrase
   cells 0xFD114..0xFEA44 (52).
5. Proof shots still missing: friend battle 0xACA74C, how-to, Victory/Defeat, result, caption,
   collection, minigame menu (unlock.py friends/mini/puchi/party/coll).
6. Static sweep of remaining MBMs (work/gfx/sheets/all); logo 打 fragment zoom check.
Tile budget: tilemapped images may not grow their tile count; run tools/gfx/tilebudget.py NAME
after every edit (insert.py fails loudly otherwise). Copy whole 8x8 cells for background repair so
tiles dedupe (see specs/stagesel.json).
