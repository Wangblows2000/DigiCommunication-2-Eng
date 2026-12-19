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

## Next (in order)
1. Title logo polish: ribbon text "Defeat! Black Gema Gema Gang" in h4x8 is barely legible and a
   ':' remnant of 打 sits at the ribbon's left end (x~60-66, y~131-140). Consider a hand-drawn 5px
   caps font or a wider redrawn ribbon. Title START button (スタート, raw) still Japanese.
2. Card OBJ labels (46, 32x32 at 0xE6D04C stride 0x204; 5 slots are blank stripes): dump palette
   at a card screen to work/gfx/pal/card.pal first; banner (じゃま/ターボ/しごと..) + name + コスト n.
3. Titles list 0xB452A4 (96x320), small UI 0xA27F0 0xA29C8 0xA2C18 0xAB9718, あなたとの/勝敗
   fragments 0xAE9BE4..0xAEF480 (24), 16x16 phrase cells 0xFD114..0xFEA44 (52).
4. Raw buttons / minigame HUD (日目, 万円, 名, status) / name-entry buttons / START: ref/KOR_STATUS.md.
5. Static sweep of remaining MBMs (work/gfx/sheets/all) for Japanese not in the 111 list.
6. Runtime shots still missing: card screen, minigame HUD + caption, how-to screens, Victory/Defeat,
   friend battle 0xACA74C. A fresh save has Play with Friends / Collection locked ("?" labels) and
   New Game starts the story: needs a progressed save or the debug menu (label デバッグ exists).
Tile budget: tilemapped images may not grow their tile count; run tools/gfx/tilebudget.py NAME
after every edit (insert.py fails loudly otherwise). Copy whole 8x8 cells for background repair so
tiles dedupe (see specs/stagesel.json).
