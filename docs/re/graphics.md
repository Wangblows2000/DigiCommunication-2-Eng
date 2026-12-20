# Graphics (tile-drawn Japanese)

## Containers (verified on all 1,258 MBM in the ROM: tools/gfx/test_codec.py)
- MBM +4 flags (bit2 tilemapped), +5 bpp, +6 w, +8 h, +10 pal entries, +12 map entries, +14 tiles,
  +16 pal ptr, +20 tilemap ptr (raw u16 entries in ROM), +24 MCM with the tile data.
- MCM +4 total size, +8 chunk 0x1000, +12 section count, +16 outer codec (0 raw, 1 RLE, 2 LZ77,
  3 Huffman), +17 inner codec under Huffman (0 none, 1 RLE, 2 LZ77), +20 section pointers.
- Layout: MBM hdr, MCM hdr, sections back to back, then tilemap, then palette (some share palettes).
- Our encoders (tools/gfx/gbacomp.py: optimal LZ77, RLE, Huffman with fresh tree or the original
  tree) never exceed the original size on unedited blocks. Huffman keeps the original symbol width
  (Korean patch: 4->8 bit on 0xACA74C froze the game).

## Relocation (runtime-proven 2026-12-19)
- Moving an MCM's sections and repointing its section pointers works: tools/gfx/reloc_test.py moved
  the title logo 0xB36C60 to 0x1800000 and filled the old slot with 0xFF; title intact, menu reached.
  Zeroing bytes of the moved copy garbled the logo, so the game reads through the pointers.
- The Korean patch's "relocation kills the main menu" note was a different bug (it rewrote MCM size
  and dropped sections). insert.py never changes MCM size/chunk/count/codec fields.
- gfx_only build: 43 chains relocated to 0x1800000+ (0xAD093C among them, cold-boot shot
  work/gfx/proof/boot_backup_init.png), boots through name entry, title and main menu.

## Title screen VRAM (JA ROM, title state, 2026-12-20)
- DISPCNT 0x1750 (mode 0, BG0-2 + OBJ). BG2 = logo 0xB36C60: 8bpp, char base 0, map 0x2000; its map
  uses tiles 186..351, i.e. the logo tiles end exactly at 0x5800 (BG1's map) and the loader places
  them at 0x5800 - count*64; palette indices are loaded +64 (bytes in VRAM = index + 64).
  BG1 = characters (8bpp, char 0x4000, map 0x5800, tiles 128..767); BG0 4bpp tiles 64..190.
  So the logo could take up to ~26 more tiles (down to BG2's map end 0x2800) if the MBM tile count
  and MCM size were raised; untested, insert.py does not do it.
- The START bell (OBJ FA686C) is affine and pulses in size: thin strokes drop out at runtime.

## Raw OBJ labels (no container)
- Menu labels: 128x32 = two 64x32 4bpp sprites (1D order), u32 header before each, stride 0x404,
  0xF8CB18..0xF9F844, OBJ palette bank 15 (work/gfx/pal/menu.pal = palette RAM dump at main menu).
- Card labels: 32x32, table 0xE6BC24..0xE72B00 stride 0x204 (the first survey started at
  0xE6D04C and missed 10: オール x3, helper cards x5, 一回やすみ, 呪い 2nd copy).
- Deck panel tabs: 32x16 pairs (large = selected, small = unselected): 仕事 F59AF0/F59BF4,
  おジャマ F59CF8/F59DFC, ターボ F59F00/F5A004, 店長 F5A108/F5A20C (bank 12, deck.pal).
- MBM id table 0xAB0004 (getter 0x08056BF4, id*4): 0x22..0x25 howto, 0x30 これまでの成績,
  0x31 titles list, 0x32 今回の評価, 0x33 rank strip (pill id at [obj+0x74], 0x0800AD88).
- Extract: tools/gfx/objlabels.py -> work/gfx/ja/obj/. Insert: gfx/en/obj/<OFF>_<w>x<h>.png.

- Menu label oval: all 37 labels share one oval shape (rim, inner rim + dot pattern, fill); only
  the palette-index assignment differs per label (tools/gfx/menulabels.py).
- Tilemapped MBM tile budgets are tight (stage select: 13 free tiles; title logo 165 slots, map
  uses all 165). tools/gfx/tilebudget.py reports new tiles needed vs free for an EN edit.

## Survey (rows; status in docs/status-gfx.md)
| Group | Items | Source |
|---|---|---|
| Captions / lyrics 160x16 | 350 | MBM 0x09F378..0x0C6424 (ref/captions_index.json) |
| Message screens (backup init, comm error, waiting, player entry) | 4 | MBM 0xAD093C 0xACBBAC 0xAB7630 0xACA74C |
| Shop/name card screens 240x160 | 12 | MBM 0xB0FA58..0xB32C64 |
| Victory / Defeat | 2 | MBM 0xB388F4 0xB0DFEC |
| Result screens (今回の評価, これまでの成績, お店ポイント) | 2 | MBM 0xAB43A4 0xAB5C4C |
| Stage select headers (ステージセレクト) | 4 | MBM 0xAD1614 0xAD2ECC 0xAD477C 0xAD6124 |
| Minigame instruction screens | 4 | MBM 0xB01928 0xB03B0C 0xB05F54 0xB07F28 |
| Title logos | 2 | MBM 0xB36C60 (title), 0x09CDE4 (small) |
| Titles list 96x320 (神様店長..) | 1 | MBM 0xB452A4 |
| Small UI (キャラ単位で選ぶ, 選曲と再生, BGM/効果音/セリフ/終了, セーブ中) | 4 | MBM 0xA27F0 0xA29C8 0xA2C18 0xAB9718 |
| あなたとの + 勝敗 fragments (12 colours each) | 24 | MBM 0xAE9BE4..0xAEF480 |
| Per-cell phrase sprites 16x16 (セーブする？ etc.) | 52 | MBM 0xFD114..0xFEA44 |
| Menu OBJ labels | 31 pairs | raw OBJ |
| Card OBJ labels | 46 | raw OBJ |
| Raw buttons, minigame HUD (日目, 万円, 名, status), name-entry buttons (カナ もどる きめる), title START drop | ? | raw, see ref/KOR_STATUS.md sections 2026-08-28 (8)/(9), 2026-08-29 |
| Title START bell (スタート) | 1 | raw OBJ 64x64 0xFA686C, bank 15 (done) |
| Card labels (banner/name/cost) + すすむ | 39+1 | raw OBJ 32x32, bank 15 (done, tools/gfx/cards.py) |
| Name-entry / choice buttons | 6 | raw OBJ 32x16 0xE385A4.. stride 0x104 + 0xE393DC, bank 14 (done) |
| Stage select やめる / viewer 削除 並べ方 buttons | 3 | raw OBJ 32x16 0xF5FB80 0xF5FE8C 0xF5FF90, bank 11, work/gfx/pal/stage.pal: Quit / Delete / Sort (done, specs/viewerbuttons.json) |
| Stage select stage tiles | 43 x 4 frames | raw OBJ 32x32, frame i data at 0xF6FCB0 + i*0x204 (u32 8 header just before), 172 frames, bank 10. Frames 4k-3..4k = stage k (3 clear-state variants + full tile). Stages: 1-5 PKO, 6-10 ブラゲマ, 11-15 商店街, 16-20 海の家, 21-23 ぴよこ, 24-28 でじこ, 29 海の家F, 30 ぴよこF, 31 ブラゲマF, 32-33 でじこF1/F2, 34-38 ブラゲマ (2nd set), 39-42 EX. Done (tools/gfx/stagetiles.py -> specs/stagetiles.json, 132 frames): BGG n, SHOP/ST. n, BEACH/HUT n (original digit kept), PIYOKO/n, DEJIKO/n (full width, tiny number line). PKO, EX kept (English). Proof work/gfx/proof/stage_tiles_en.png |
| Fukuwarai phrase cells (セーブする？ もう一回やる？ キャラをえらぶにょ さっさとえらぶにょ, part labels みぎめ ひだりめ みぎまゆ ひだりまゆ はな くち) | 51 + cursor | 16x16 MBMs 0xFD198..0xFEA44, one per kana, shown as consecutive 16 px sprites: phrase drawn across the strip and cut (tools/gfx/phrases.py): Save? / Play Again? / Pick a Character, nyo / Hurry Up and Pick, nyo / Right Eye, Left Eye, Right Brow, Left Brow, Nose, Mouth. 0xFD114 = cursor, 0xFD034/0xFD0C4 = plain boxes. Proof work/gfx/proof/fukuwarai_en.png |
| Titles list 96x320 | 13 | MBM 0xB452A4 8bpp tilemapped: done (tools/gfx/titles.py), script names (ui:0xaaff00..): God .. Poverty God Manager; イケてる店長 = Cool Manager (no script string) |
| あなたとの勝敗 strips | 12 pairs | 64x32+32x32 8bpp at 0xAE9BE4..0xAEF480 = name card region x16..111 y120..151 (a 6th row for a friend's card): done (tools/gfx/anata.py) "W/L vs. You" in the card label style, background from the EN card. Not seen at runtime (needs a traded friend card) |
| Board day counter 日目 | 1 | raw OBJ 32x16 0xE3D168 bank 10 (digit sprite 8x16 0xE3CF04 at +8): boxed "DAY" right of the digit (done, specs/hud.json; "1 DAY": the digit sprite sits left, no room for "DAY 1") |
| Board 終了 stamp | 1 | raw OBJ 16x16 0xE73718 bank 9: "END" (done, specs/hud.json) |
| Status words above characters (よびこみ 販売 整とん 会員 にせ.. ガード) | 12 words | 4bpp MFM 0xD81758 (8x16, 48 glyphs, codes 0x30..0x5F, 4 glyphs = one 32x16 word; tools/gfx/font4.py, gfx/en/font4/D81758.png): Touting, Selling, Tidying, Members, FAKE + word, Guard (done, specs/hudwords.json). Only the HUD draws this font (poison test: k8/k10/k12 do not draw these labels) |
| Big banner glyphs あと N 万円 / 人 / 日 / 破産まで / サドンデス / 勝敗 | 28 glyphs | MBM 0xD7CBC4 448x32 (16x32 cells: 0-9, あ と 円 人 日 万 億 破 産 ま で サ ド ン デ ス 勝 敗). todo: English needs the composing code (glossary writes 300万円 as 3,000,000 yen: a glyph swap cannot add the zeros) |
| Small UI (キャラ単位で選ぶ, 選曲と再生, 効果音/セリフ/終了, セーブ中) | 4 | done: Choose by Character, Choose & Play Songs, SFX / Voices / Exit (BGM kept), Saving (specs/smallui.json) |
| Fukuwarai part labels (ひだりめ ..) | 6 | = the phrase cells above (done) |
| Fukuwarai save-slot list (01 ———点 / ———店長) | - | font strings, not art: ui:0x15d678 "%10d点", ui:0x15d690 "%10s点", ui:0xfc314 店長 (clipped "Mana"); engine handoff in docs/status.md. Proof work/gfx/proof/fukuwarai_saves_en.png |
| Profile card "0勝 0敗", Manager Ranking 位/億/万/store names | - | font text (OBJ VRAM, no ROM source): "%6d勝%6d敗" at 0x95588; engine handoff in docs/status.md |
| Sweep finds (flag, PTS mark, CG thumbnails, storefront signs) | 13 done + todo list | see §Sweep |
| Broccoli logo 0x1197A8, 0xADBA94 | 2 | company logo: kept |
## Sweep (tools/gfx/sweep.py -> work/gfx/sheets/sweep/, list.txt maps sheet -> images)
798 MBMs without an EN redraw: small (<=64 px) 439 on sweep_s_00..09, mid 116 on sweep_m_00..02,
large 243 on sweep_l_00..15.
- sweep_s_00..09 read 2026-12-19. No Japanese: props, Fukuwarai face parts, clouds, stars, items,
  GAME OVER / SCORE / TIME UP! / Perfect! / BONUS / COMBO / MAX / PUSH ST / TIME EXTEND (English
  already), CG thumbnails (art only).
- Done (gfx/specs/sweep.json): 0x0EA280 てん -> "PTS" (tiny caps, orange/white); shop flag 大セール
  0xAB89E0 0xAB8BE0 0xAB8DE4 (3 wave frames) -> vertical "SALE". CG gallery 32x32 text-card
  thumbnails 0xAE1464 システム, 0xAE21C4 サブゲーム, 0xAE4F98 0xAE5410 0xAE55CC ミッション
  (tools/gfx/thumbs.py): white card + X rebuilt, heading SYSTEM / SUBGAME / MISSION in tiny caps,
  body (1-2 px blur, unreadable in Japanese too) as grey greeking in the same line layout.
- sweep_m_00..02 and sweep_l_00..15 read 2026-12-20. No Japanese: speech bubbles, portraits,
  backgrounds, gems, rank strip 0xB43258 (SSS..C-, English), sound test 0x9E1B8 (English),
  roulettes, shop rooms, story CGs without lettering, 0xABC7BC (line art strip).
- Kept: Broccoli company logo 0x1197A8 / 0xADBA94 (ブロッコリー, with BROCCOLI under it).
- Done (gfx/specs/signs.json, new redraw op `bgfill`): Black Gamers storefront 0xCDA5B4
  ブラックゲーマーズ -> "BLACK GAMERS", テレビゲーム -> "VIDEO GAMES" (two window panes); Gamers
  storefront 0xCD5488 テレビゲーム -> "VIDEO GAMES" (red); 0xCEE5C4 病院 -> "HOSPITAL".
- Done 2026-12-20 (gfx/specs/scenery.json, tools/gfx/evil.py): 0xCF1F6C, 0xCE9FE8, 0xCE2C94,
  0xCE6FC0, 0xCDF54C, 0xCFFB4C, 0xD037A8, 0xD07628, CG 0xC9DC28. Big banner 0xD7CBC4 done
  (tools/gfx/bannerfont.py). Remaining: see docs/status-gfx.md Next.
- Done 2026-12-20 (tools/gfx/signs2.py jobs, sfx()): CG 0xC50100 red SFX arc -> LOOM! / WHIRRR
  (red B / yellow S kept), CG 0xCB141C awning ブラックゲーマーズ -> BLACK GAMERS.
- Session 11 (signs2.py): 0xCEE5C4 small sign あきち on the grass at the picture bottom (survey
  miss; wraps image rows 155..159 + 0..14) -> VACANT / LOT (job_cee5c4). 0xC16058 right tile edge
  restored (gap was inpainted blue). 0xCB141C awning = flat index 93 (fill, not inpaint; hem and
  dog ears protected). 0xC9DC28 kanji residue specks cleaned (evil.py). 0xCE9FE8 SALE nobori
  redrawn inside the tilted banner; 0xCFFB4C SUPER in a heavy face; 0xCDF54C Super Omochan in
  Fredoka inside the cloud plate.
- Result screen Shop Points: g12x16 MFM 0xD823EC (16x16 4bpp row-linear cells, codes 0x20..0x3F;
  engine prints "%d.%02dM", tools/asm/points.asm). Glyphs , . M B added by tools/gfx/g12x16.py
  (gfx/en/font4/D823EC.png): in the ROM (codes 0x2E / 0x3C, data checked) but they render BLANK
  in game ("118 95", proof work/gfx/proof/result_points_blank_en.png): the draw path
  (0x08071310 -> font vtable [font+0x68]+4) shows only the JA-used codes. Engine side.
- Deck editor panel (raw OBJ, specs/deckpanel.json): tabs 0xF59AF0 / 0xF59DFC / 0xF5A004 /
  0xF5A20C (32x16, bank 12), buttons 0xF603C0 (32x64, bank 13).
- todo list as surveyed (scenery / CG lettering, 240x160 8bpp linear, no tile budget): 0xCD5488 / 0xCDA5B4 side
  vertical sign "..ーマーズ" (cut at the right edge) and top-left fragment; 0xCDF54C (shop sign
  スーパー..おでんちゃん?), 0xCE2C94 (shop board ぷちこ.. + あ), 0xCE6FC0 (building sign, partly
  cut), 0xCE9FE8 (street shop signs ラーメン.. vertical), 0xCF1F6C beach street (海の家, 中田屋,
  中田屋旅館, 焼いかそば おでん, 貸, かき氷, 氷), 0xCFFB4C / 0xD037A8 shop interior signs,
  0xD07628 vertical scroll, CGs 0xC50100 and 0xCB141C (katakana sound effects), 0xC9DC28 (big
  kanji in the background), 0xCA7490 (street signs), 0xC16058 (blue sign: zoom to check).
  0xCBE4F4 "GAME" is English.

## Japanese drawn by text fonts on the board (engine handoff, not graphics)
Poison tests (tools/gfx/qa/poison.py) show these come from strings, not art: shop HUD "0人"
(string "人" at 0x1458CC, k10/k12), "%d人の" 0x145868, shop name "ゲーマーズ<name>店",
stage-select condition text ("勝利条件：300万円かせぐ"). Strings "よび+%d" "整と+%d" "販売+%d"
"会員+%d" at 0x143370.. (8-byte slots) are not in text/ja/ui.json either. No MFM glyph slot was
changed by graphics: the only font patched is the HUD-only 4bpp 0xD81758.

## Board / shop QA tools
- unlock.py `shop` / `board`: opening A-tap count per build (TAPS; Japanese script detected by
  comparing 0xD00000..0xD80000 with rom/). The EN "blank shop" frame (2026-12-19) was not a build
  bug: the JA route's 101 taps land on the opening's star-background fade in EN (English lines
  take more pages); EN needs 108. Same scenes, same order (compared shot by shot).
- tools/gfx/qa/oam.py STATE ROM --box: sprites in a screen area, raw ROM source, --png.
- tools/gfx/qa/objsrc.py STATE ROM N: a sprite's tiles in raw ROM or inside any MCM.

## Save mirror / unlock
EEPROM 8 KiB (8-byte blocks byte-reversed in .sav). EWRAM mirror: object [0x030011A4]=0x02002180,
data base [obj+4]=0x02002198. Bit getters 0x08055B38 (+0x776), 0x08055B74 (+0x77E), 0x08055BB0
(+0x786): stage bitsets; 0x08055CA4 (+0x7E7): menu flags (bit1 Friends/Collection/Continue, bit2
Stage Select; main menu 0x08002DDC). tools/gfx/qa/unlock.py writes them at the title screen.

## Japanese-left check on unchanged graphics (2026-12-20)
Scope: every extracted image with no English redraw = byte-identical to the JA original in the build:
772 MBM (work/gfx/ja/mbm minus gfx/en/mbm) + 59 raw OBJ (work/gfx/ja/obj minus gfx/en/obj).
- OCR backstop (skill ocr_jp.py, rapidocr, --scale 3) on all 831: 1 flagged, 0x09AFC0 240x56
  (Game Boy-green room strip; the "text" is a wall vent) = false positive. Recall check on 80 known-JA
  originals: 27/80 flagged, so OCR alone is not proof; the visual passes below are the check.
- 59 OBJ read at 3x: no Japanese (stage tiles PKO n / EX n, blank card stripes, SELECT / START / B
  buttons, "?" pill F953A0/F957A4, digit "1" E3CF04; F85358/F8555C are not graphics).
- 88 unchanged 240x160 CG/scenery re-read at 2x (the session-6 sweep read them at 1x): SURVEY MISS
  0xCCC144 (CG, two students on Maneki Neko Street) red cat sign 福, cut らー on the orange sign,
  kana on a red panel and kanji on a lantern -> fixed (signs2.py job_ccc144: LU/CK, "RA", fragments
  erased). Rest clean: 0xC08170 sign = GAMERS logo, 0xC3B5F4 cake plate / 0xC111B4 bus plate /
  0xC80F08 GBA HUD / 0xC60378 note = unreadable marks, 0x118674 "Pocket Ring Ring" English.
- (Done 2026-12-20, see the 3x re-read below) Formerly not re-read at zoom: 91 portraits 120x160, 92 mid
  (65..95 px), 430 small (<=64 px), 71 other large sizes (128x88, 256x256, 168x144, ..).
  Kept by ruling: Broccoli logo 0x1197A8 / 0xADBA94.
- 3x re-read of the 684 unchanged non-240x160 MBMs (2026-12-20): tools/gfx/sweep3x.py ->
  work/gfx/sheets/sweep3x/s3_00..s3_34.png (list.txt = images per sheet). All 35 sheets read
  (s3_00..34), suspects zoomed 6-10x. No Japanese lettering to redraw. Checked and clean: 0xDD7228 /
  0xDD7070 parchment panels (faint grain is sparse 1-step dots, not text), 32x24 CG-album thumbnails
  0xADCBFC..0xAE9978 (signs are colour blobs at that size), shop rooms 0xB3A1E0/0xB3C290/0xB3E4BC/
  0xB40B78 (wall poster = greeked lines, pillar "G"), GB-style strips 0x09AFC0 ("GF" sign) /
  0x09C548 ("DIGICHARAT" stage), lucky bags 0xAB8FF0.. (unreadable 5x4 mark), mugs/armbands "B".
  Kept as character design (costume emblems, like an anime costume): Gema Gema Gang grunts' red ゲ
  chest emblem 0xB79B6C / 0xB7A24C / 0xBD56A0 / 0xBD5E48, green mascot's black belly mark 0xB50E0C.
  Kept by ruling: Broccoli logo 0x1197A8 / 0xADBA94.
- Storefront 0xCD5488 seen in a scene via a test ROM (MBM id table entry 0xAB18FC = 0xCFFB4C
  repointed to 0xCD5488, story --chapter 11, 14 A-taps): work/gfx/proof/storefront_gamers_cd5488_en.png.
  Its real scene (script 0xD22DE4, Fake Dejiko arc climax, id 0x5CA at 0xD23128) was not reached:
  story --chapter 22/24/25 stay black on cold boot.
