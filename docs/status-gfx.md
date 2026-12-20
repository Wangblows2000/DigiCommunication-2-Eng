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

## Session 6 (2026-12-20)
- Sweep finished: all 29 sheets read (docs/re/graphics.md §Sweep). Redrawn: PTS mark 0x0EA280,
  SALE flag x3, 5 CG text thumbnails (tools/gfx/thumbs.py), storefront signs BLACK GAMERS /
  VIDEO GAMES x2 / HOSPITAL (gfx/specs/signs.json; new redraw.py op `bgfill`).
- Fukuwarai save list 点/店長, profile card 勝/敗, Manager Ranking 位/億/万/store names = font
  strings: offsets in docs/status.md "For engine".
- Banner sheet 0xD7CBC4: skipped (docs/re/graphics-banner.md not written yet).
- Proof (cold boot, build/nyo_en.gba sha1 3baf02dd.., build.py rc 0, all redraws above in):
  work/gfx/proof/coll_mini_menus_en.png, friend_battle_en.png
  (0xACA74C "Player entry in progress."), howto_en.png, ranking_en.png, fukuwarai_saves_en.png,
  album_locked_en.png, profile_card_en.png. Routes: unlock.py + --then scripts, e.g. puchi then
  "tap A; DOWN x2; A" = how-to; card then "DOWN; A; A" = own profile card.

## Session 7 (2026-12-20)
- Big banner sheet 0xD7CBC4 done (tools/gfx/bannerfont.py): A-Z / ",!-.?+" hand-drawn 6x12 masks
  doubled to 6x24 in the digits' style (navy outline, digits' per-row gradient), W / L 14x28 in
  the old 勝 / 敗 cells. Tile budget 79 new / 140 free. Cold-boot proof work/gfx/proof/banner_en.png
  ("300 PEOPLE / TO GO"; route: tools/qa/cardphase_route.txt lines 1-26, 31 x "tap A 40", ~80 frames).
- New redraw.py ops: `aafit` (TTF rendered large, bilinear downscale, blended + quantized to the
  image palette; outline, shadow, gradient, vertical, angle, `only` [a,b) per-colour runs,
  `under` = draw behind), `poly`. Fonts in gfx/fonts (Bangers, Permanent Marker, Kalam: OFL/Apache,
  from npm @fontsource; Liberation Serif Bold). tools/gfx/gridzoom.py (coordinate grid zoom).
- Scenery signs (gfx/specs/scenery.json, sheet work/gfx/sheets/scenery_en.png): beach street
  0xCF1F6C (NAKATAYA INN, BEACH HUT/NAKATAYA, SQUID/SOBA ODEN/SNACKS, BEACH HUT banner, RENT,
  BEER, SHAVED ICE, ICE x2), street 0xCE9FE8 (LUCK, SLURP/RAMEN, SLURP!, RAMEN lantern, CLEANING,
  SALE), Ankorodo 0xCE2C94 (Ankorodo, A noren, PUCHIKO-YAKI incl. the wrapped top rows), Charisma
  0xCE6FC0 (刈巣魔 = ui:0xab14a8, drawn across the row-0 wrap), Super Omochan 0xCDF54C, shop interior
  0xCFFB4C (GAMERS logo, SUPER, SALE, LOVE poster), B shop 0xD037A8 (GAME box), scroll 0xD07628
  (NYASO). CG 0xC9DC28 悪 -> "EVIL" behind the three members (tools/gfx/evil.py). Uncertain
  readings: work/gfx/flags.tsv. Note: 240x160 scenery wraps (picture row 0 = image row 24).
- build.py rc 0 (sha1 3b9689bc..), cold boot to title ok. Not yet seen in-game (story scenes).

## Next (in order)
1. Owner direction (2026-12-20): logos / large art must look professional and match the original's
   anti-aliased look: re-render the title-logo ribbon lines ("DEFEAT!", "BLACK GEMA GEMA GANG",
   specs/logo.json, now 5-row tiny caps) with `aafit` (large TTF, bilinear downscale, quantize to
   the logo palette; tile budget 165 slots: check tilebudget.py), same for the small logo
   0x09CDE4 and the VIDEO GAMES panes on 0xCD5488 / 0xCDA5B4 (now thresholded pixel text: redo with
   aafit, slanted Bangers like テレビゲーム).
2. Scenery left: 0xCA7490 (same street as 0xCE9FE8 with people in front: reuse the 0xCE9FE8 sign
   ops, offsets differ), 0xCD5488 / 0xCDA5B4 right-edge vertical yellow sign (..ーマーズ -> GAMERS,
   cut at the edge) and top-left 大バ.. fragment, 0xC16058 (blue sign, zoom first), CG sound-effect
   lettering 0xC50100 (diagonal red/yellow katakana behind the four members, probably
   グランドオープン: needs an `under` redraw like evil.py) and 0xCB141C (black brush katakana
   on the orange awning across the top, cut by the image edge).
3. Proofs still missing: Victory/Defeat, result screens, a caption in-game, titles list 0xB452A4
   (screen not found: not the profile card, whose title is font text), W/L strip (needs a traded
   friend card), gallery thumbnails (Album shows ???? until CGs are unlocked: find the CG unlock
   bits for unlock.py), the redrawn storefronts (story scenes).
Tile budget: tilemapped images may not grow their tile count; run tools/gfx/tilebudget.py NAME
after every edit (insert.py fails loudly otherwise). Copy whole 8x8 cells for background repair so
tiles dedupe (see specs/stagesel.json).
