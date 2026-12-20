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

## Session 8 (2026-12-20, owner direction: smooth, faithful logos and large art)
- New: tools/gfx/smooth.py (8x render per glyph with stacked stroke layers / hollow cut, bilinear
  downscale, blend + quantize, harmonic and row inpaint, tile mask), tools/gfx/logo.py (title logo
  0xB36C60 + small logo 0x09CDE4; replaces specs/logo*.json, deleted), tools/gfx/signs2.py (smooth
  sign jobs; builds on the redraw.py spec of the same picture, so run redraw.py first).
  Font: gfx/fonts/Fredoka-{Bold,SemiBold,Medium}.woff (OFL, npm @fontsource/fredoka).
- Title logo: kana erased, tilted squares rebuilt by inpaint, "DigiCommunication" bouncing/tilted
  glyphs magenta->yellow with white + grey rings and shadow (like the kana); ribbon "BLACK GEMA GEMA
  GANG" white AA, "Defeat!" tab above the ribbon start, "nyo" on the badge. Tile budget 107/107.
  Small logo: hollow letters (pale-yellow ring, dark drop edge) on the staff band (row inpaint keeps
  the staff lines). Budget 102/102. Proof work/gfx/proof/title_logo_ja_en_{1x,3x}.png, title_en.png.
- signs2.py jobs: 0xCD5488 / 0xCDA5B4 VIDEO / GAMES panes (Fredoka, red / white), BLACK GAMERS
  brush sign in Permanent Marker (bgfill removed from signs.json), right-edge vertical GAMERS on
  both, 大バ.. strip -> BIG / SALE; 0xCA7490 SLURP / RAMEN / SLURP! / LUCK; 0xC16058 blue letter
  tiles -> "G" / "A" (unreadable kana fragments cut by the frame: flag).
- Coordinator QA items: deck/shop list START buttons 決める -> Done (0xF5FD88) and コピー -> Copy
  (0xF5FC84) in specs/viewerbuttons.json (palette work/gfx/pal/deck.pal bank 13); proof
  work/gfx/proof/shop_list_done_en.png. Fukuwarai "Pick a Character, nyo" cut = marquee, same in
  JA (proof fukuwarai_marquee_ja_en.png). Cards & Shop bubble 3rd line = font text: docs/status.md.
- build.py rc 0 (sha1 069d6da8..), cold-boot title ok.

## Session 9 (2026-12-20)
- signs2.py: new `sfx()` helper (CG sound effects in picture space: erase ink + black drop shadow +
  AA edges, harmonic backdrop fill quantized to the grey ramp, text drawn only over backdrop, keep-out
  and keep rects), `grown()` (dilate without wrapping round the picture), unwrap/rewrap (row 24).
  Jobs: 0xC50100 red SFX arc -> LOOM! (left) / WHIRRR (top), Bangers, red with black drop shadow,
  red "B" and yellow "S" kept (Latin); 0xCB141C awning ブラックゲーマーズ -> BLACK GAMERS (Permanent
  Marker like 0xCDA5B4; "ACK .. ERS" visible around her head). Readings flagged in work/gfx/flags.tsv.
- Smudges fixed: 0xCA7490 white blob between SLURP / RAMEN + grey dot under RAMEN; 0xCD5488 grey
  blob left of the GAMERS side sign (white tile + grout lines continued).
- QA pass: tools/gfx/finalsheets.py -> work/gfx/sheets/final_{screens,captions,wide,small,obj}_NN.png
  (every redraw as JA | EN). Read and fixed: titles list 0xB452A4 now bold h6x12 (h5x10 bold when
  too wide), background = column-0 cell per row (stray dither dots gone), budget ok 296/454;
  redraw.py bold W/w no longer fills the 1-px gaps (was a barred "W"): name cards 12 "Total W/L",
  W/L strips 12 regenerated (9 px each). tools/gfx/cmpcrop.py = JA | EN crop (--pic = unwrapped).
  Read: wide_00/01, small_00/01, obj_00, screens_07. NOT yet read: final_screens (21 other
  sheets), final_captions_00..08, final_obj_01..06.
- In-game proofs (cold boot, tools/qa/progress.py from the engine agent, build sha1 efe703d7..):
  work/gfx/proof/victory_en.png (+ _pre/_post), result_rating_en.png, result_after_en.png,
  saving_story_en.png, board_story_en.png (story --chapter 6 --win, A every 90 frames: Saving ~40,
  board ~50, VICTORY step 74, Today's Rating 90/91), album_thumbs_en.png (memories --cg, then A),
  memories_menu_en.png, profile_card_own_en.png, friend_card_wl_vs_you_en.png ("W/L vs. You" row:
  profile --friend, then "DOWN, A, DOWN, A"), sound_test_en.png (memories, DOWN, A).
- FOUND: result screen shop-points value "1億1895万" (big digits, BG layer, no OAM) still shows
  億 / 万: source not found yet (not 0xDD7070/0xDD7228; g12x16 MFM 0xD823EC has 32 glyphs, codes
  0x20..0x3F: likely digits + 億 万; check with vramfind on work/gfx/proof/p3/result91.st).

## Session 10 (2026-12-20)
- Results 0xAB43A4 / 0xAB5C4C: the lavender blob behind "Today's Rating" / "Record So Far" had
  bar stubs from the row erase; new redraw.py op `blob` (convex hull of the backdrop colours,
  `clear` px away from lettering AA that shares them) rebuilds it; `snaptiles` (changed tile ->
  most similar original tile when <= max px differ, `avoid` ink colours) keeps the 4bpp tile
  budget (was "MBM 0xAB43A4 out of tiles": now 97/101 and 107/107).
- Name cards (tools/gfx/cardlabels.py -> specs/namecards.json): the whole-row pfill copied
  background motifs 48 px left ("amesames", doubled bows, "IIIMERS"). Now op `mfill` = label
  footprint only (ink colours dilated), with a tile-budget search (periods 48/8/16/24/96, grow
  1/0, then one pfill row, PF_ORDER per card). 0b1815c ("All games gather here." script): erase
  of dark outline only + hidden "A" redrawn with new op `aaline` (AA strokes) + first "l" copied.
  All 12 cards within budget.
- g12x16 digit font (MFM 0xD823EC) is 16x16 4bpp ROW-LINEAR cells (font4.LINEAR): extracted to
  work/gfx/ja/font4/D823EC.png; tools/gfx/g12x16.py draws ',' '.' 'M' 'B' (codes 0x2C 0x2E 0x3C
  0x3D) in the digits' style (fill 4, outline e, shadow d, light c) -> gfx/en/font4/D823EC.png;
  insert.py applies it ("4 glyphs changed"). Not yet seen in-game (results route is long).
- Deck editor panel (raw OBJs, palette deck.pal banks 12/13, specs/deckpanel.json): tabs
  0xF59AF0 Job (h6x12), 0xF59DFC Nuisance (h4x8: 8 letters in 32 px, small like the JA kana),
  0xF5A004 Turbo, 0xF5A20C Manager (h5x10); buttons 0xF603C0 A Add / B Drop / R Info / SELECT
  List (h5x10; "Remove" does not fit the 21 px beside the B icon in any readable font). Proof
  work/gfx/proof/deck_panel_en.png (progress.py deck --cards 5).
- FOUND, not fixed: card banners NUISANCE (31 px) and MANAGER (30 px) in tools/gfx/cards.py are
  wider than the card frame (x 3..28) and touch the next card ("NUISANCENUISANCE" in the deck
  grid). Needs narrower letterforms or a ruling on the banner word.
- Read: screens_00..11 (fixed above; Stage Select h5x10 title kept: JA 12 px glyphs need 2 more
  tiles than the 1 free). build.py rc 0, sha1 4065d681.., deck route ok.

## Session 11 (2026-12-20)
- Card banners: tiny.py condensed face `tinyc` (PICO-8 style 3-wide M/N, 2-wide C/E/S/L, TT
  ligature); cards.py banner = navy plate inside the frame x 3..28 (NUISANCE / MANAGER 26 px),
  names too wide for 24 px use tinyc for the whole card, outline clipped at the frame. Deck grid
  proof work/gfx/proof/deck_grid_en.png: no bleed between cards.
- Read and fixed: screens_12..21, captions_00/01 (others: same renderer, all k10), obj_01..06.
  Fixes: C16058 tile gap, C50100 hair clip kept, C9DC28 specks, CB141C awning flat fill, CDF54C
  Omochan font/fit, CE9FE8 SALE nobori, CFFB4C SUPER, NEW CEE5C4 VACANT / LOT sign (survey miss),
  captions ☆ -> ★ (JA uses ★; captions.py NORM), menulabels F95BA8 Manager Ranking pill (roles fix:
  was a dark pill with light specks). flags.tsv re-read at zoom (notes updated).
- Proofs: deck_grid_en.png, cg_evil_en.png (album), result_points_blank_en.png (bug below).
- build.py rc 0, sha1 b8362c95.., cold boot to title ok.

## Session 12 (2026-12-20)
- final_captions_02..08 read: no issues (glossary tics nyo/pyo/nyu/gema, Lady Pyocola, Piyoko ok).
- CG album route: memories --cg, A (grid), A (viewer), then R / L step through every CG
  (R x4 = 0xC50100, x11 = 0xC16058, x18 = 0xCB141C). New tools/gfx/qa/st.py (load a state + run a
  gbarun script), tools/gfx/qa/lose.py (progress.py with the rival's money maxed: Defeat route).
- 0xC50100: dark quantize specks around LOOM! / WHIRRR removed (signs2.py despeckle() in sfx()).
- Cards (tools/gfx/cards.py): CROWD SWAP -> CUSTOMER SWAP (script name; tinyc 27 px with T-O kern,
  redraw.py text op `kern`), MANAGER CARD -> CARD BAN (店長カード×(きんし) = Manager Card Ban; red X
  erased). SURVEY MISS fixed: 10 card slots 0xE6BC24..0xE6CE48 (stride 0x204) were still Japanese
  in the deck editor: ALL PUPPET / ALL SLACKING / ALL TURBO, helper cards GEMA, AKARI USADA,
  DEJIKO'S MAMA, MILFEULLE, PIYOKO (the JA face shows only the name), LOSE A TURN (一回やすみ, no
  script string), CURSE (2nd copy). tinyc F is now 2 wide.
- SURVEY MISS fixed: deck panel tabs come in pairs (+0x104 = other size): F59BF4 Job (small),
  F59CF8 Nuisance, F59F00 Turbo, F5A108 Manager (large) added to specs/deckpanel.json.
- Proofs (cold boot, build sha1 d958154d.., build.py rc 0), work/gfx/proof/: defeat_en.png
  (lose.py story --chapter 6 --win, A every 90 frames, step 75), caption_soundtest_en.png (song
  title + voice caption), cg_c50100_en.png, cg_c16058_en.png, cg_cb141c_scene_en.png (story ch. 21
  opening), storefront_black_gamers_en.png (ch. 11 opening, 0xCDA5B4), beach_street_en.png (ch. 26),
  shop_interior_cffb4c_en.png, deck_helpers_en.png / deck_ban_swap_en.png (deck --cards 5
  --deckrow "", DOWN x6/x8), titles_cell_forced_en.png (see below).
- Titles list 0xB452A4 = MBM table 0xAB0004 id 0x31 (getter 0x08056BF4). The result screen draws
  its rank pill from id [obj+0x74] at 0x0800AD88 (0x33 = rank strip 0xB43258); a test ROM with
  `movs r0,#0x31` there shows the titles list in the pill (Useless Manager .. God Manager roulette):
  renders fine. The real screen (probably これまでの成績 0xAB5C4C, id 0x30) was not reached.
- Found, not graphics: "1 Gema Coins" plural; album titles cut in the bubble ("Dejiko Is Sick", ny;
  "Black Gema Gema Gan"); Manager Ranking 位/億/万 still Japanese (known); Shop Points "118 95".

## Session 13 (2026-12-20)
- Glossary sweep (tools/gfx/termgrep.py JA-term -> script EN): menu label データを交換する
  "Exchange Data" -> "Trade Data" (script: trade); other menu labels, cards, scenery, howto, small UI
  match the script/glossary. Kept: stage tile "SHOP ST." (Shopping Street Arc; "STREET" does not fit
  21 px in tiny), card "MILLION YEN" (no script name for the card; text writes 1,000,000 yen).
- CUSTOMER (Customer Swap card) now 26 px inside the frame (ST ligature kern); MILFEULLE stays 27 px
  (helper cards break the frame in JA too).
- Storefront 0xCD5488 in-game (test-ROM swap, docs/re/graphics.md): GAMES pane now as tall as VIDEO,
  tilted clear of the head (signs2.py GAMES_RECT; also on 0xCDA5B4).
- Polish from the proof contact sheets (tools/gfx/proofsheet.py -> work/gfx/sheets/proof_NN.png):
  sound test SFX / VOICES / EXIT in bold caps like BGM (was mixed fonts); deck tabs: small variants
  F59BF4/F59DFC/F5A004/F5A20C now h4x8 (Turbo/Manager small looked large and overlapped), Nuisance
  large h5x10; "Cherry Blossoms & / Caterpillars, nyu" label k10 sp1 (sp0 glued "ill").
  Fresh proofs: deck_tabs_en, stage_select_fresh_en, fukuwarai_menu_en, petit_games_menu_en.
- Japanese-left check of unchanged graphics: docs/re/graphics.md §Japanese-left check; survey miss
  0xCCC144 fixed (signs2.py job_ccc144).
- New tools: termgrep.py, proofsheet.py, qa/taps.py (gbarun --then with absolute shot paths).
- build.py rc 0, sha1 bd2bf282.., cold boot to title ok.
- Seen, not graphics (engine): banner "0times" (no space), fukuwarai save list 点 / "Mana",
  ranking 位/億/万, result values overflowing the panel ("99,990,000" past the right edge).

## Session 15 (2026-12-20, final professional pass: logos first)
- Title logo 0xB36C60 (tools/gfx/logo.py): wordmark taller/condensed (SX 0.74, caps x1.45,
  baseline 118.5) so it fills the squares like the kana; crisper white + grey rings, more saturated
  fill; squares under the erased kana rebuilt by nearest-colour fill (new smooth.nearest_fill; the
  harmonic inpaint left olive mud) with the kana's ring/shadow indices never used as seeds.
  Ribbon: crisp 1-px pixel caps "BLACK GEMA GEMA GANG" following the ribbon curve (AA blur was
  unreadable), "DEFEAT!" on a pink tab growing out of the ribbon (same caps, no mixed fonts),
  "nyo" badge as crisp 1-px strokes in the kana's red. Budget 118/118.
- Small logo 0x09CDE4: taller wordmark, the kana's blue glow erased and redrawn behind the English,
  ring / drop edge as crisp 1-px lines (palette 7 / 13 / 14). Budget 107/108. Not seen in-game
  (screen unknown; not the sound test).
- Title START bell FA686C: taller letters (Inter Black 15, sx 0.8) + hand R (tools/gfx/startfix.py,
  run after redraw.py titlestart.json): the bell is an affine OBJ that pulses, and the font R read
  as "K" when a column dropped. Proof frames work/gfx/sheets/f15/start_frames2.png.
- VICTORY / DEFEAT banners 0xB388F4 / 0xB0DFEC: new tools/gfx/banners2.py (Fredoka Bold, rounded
  like the maru-gothic kanji, as tall as the kanji, ring + rim / extrusion, staggered DEFEAT; index
  choice keeps the original's per-row duplicate indices). gfx/specs/banners.json deleted.
- Manager titles list 0xB452A4: titles.py SMOOTH mode (Fredoka Bold 8x, outline + drop shadow in
  each band's own colours); the bold pixel "M" read as "Il". redraw.py bold M keeps its gap.
- Before/after: work/gfx/sheets/f15/logo_before.png -> logo_after.png, small.png -> small7.png,
  banners.png -> banners4.png, titles.png -> titles3.png / titles4.png, start2.png -> start3.png.
- In-game (cold boot, work/gfx/build/nyo_gfx15.gba via build.py --out, rc 0): work/gfx/proof/
  title_f15_en.png, title_f15_{ja,en}_4x.png, title_sound_f15_en.png, victory_f15_en.png
  (+ Today's Rating), defeat_f15_en.png (progress.py / lose.py story --chapter 6 --win, taps.py
  A every 90 frames: banner at step 99 this build).
- Title VRAM (docs/re/graphics.md): logo BG2 8bpp tiles end at 0x5800 (BG1 map), start computed
  from the tile count; up to ~26 more tiles would fit above BG2's map. Not used (budget kept).
- Not redone this pass (read earlier, judged ok): cards, stage tiles, menu labels, captions, HUD.
  Weak spots left: card FORGET-FUL hyphen; START A counter tiny.
- Session 16 (final QA 16): START bell A and R redrawn (startfix.py: 2-px strokes, 3x3 counters,
  top band colour 4); reads START on all 30 cold-boot pulse frames (sheets/f15/start_frames3.png).
  FORGET-FUL kept: FORGETFUL is 31 px in tinyc, the card frame holds 26.

## Next (in order)
0. DONE 2026-12-20: 3x re-read of all 684 unchanged non-240x160 MBMs (tools/gfx/sweep3x.py, 35
   sheets, docs/re/graphics.md): no Japanese to redraw; costume emblems (grunts' ゲ, mascot belly
   mark) kept as character design. build.py rc 0, sha1 879ba516.. Still open: in-game shot of
   0xCCC144 (CG album, memories --cg) and of the real 0xCD5488 scene (Fake Dejiko arc climax).
1. Shop Points "118.95M": '.' and 'M' render blank although the glyphs are in the font (see
   docs/re/graphics.md): engine handoff (or remap to codes the draw path shows).
2. W/L big-banner cells: composer 0x0807FA6C from screen 0x080072CC (menu state table 0x0809533C);
   not reached. 0xCD5488 Gamers storefront not yet seen in a scene.
3. Consistency sweep left: only cards checked against all.final.tsv; still to check menu labels,
   stage tiles, scenery words, howto screens against glossary/script terms.
Tile budget: tilemapped images may not grow their tile count; run tools/gfx/tilebudget.py NAME
after every edit (insert.py fails loudly otherwise). Copy whole 8x8 cells for background repair so
tiles dedupe (see specs/stagesel.json).
