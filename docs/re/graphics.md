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

## Raw OBJ labels (no container)
- Menu labels: 128x32 = two 64x32 4bpp sprites (1D order), u32 header before each, stride 0x404,
  0xF8CB18..0xF9F844, OBJ palette bank 15 (work/gfx/pal/menu.pal = palette RAM dump at main menu).
- Card labels: 32x32, table 0xE6D04C..0xE72B00 stride 0x204 (46 slots).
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
| Stage select stage buttons (商店街n), Bやめる | ? | runtime: unlock.py stage (todo) |
| Fukuwarai part labels (ひだりめ ..) | ? | runtime: unlock.py party (todo) |
| Broccoli logo 0x1197A8, 0xADBA94 | 2 | company logo: kept |
Not yet done: a full visual sweep of the other ~800 MBMs (contact sheets in work/gfx/sheets/all/).

## Save mirror / unlock
EEPROM 8 KiB (8-byte blocks byte-reversed in .sav). EWRAM mirror: object [0x030011A4]=0x02002180,
data base [obj+4]=0x02002198. Bit getters 0x08055B38 (+0x776), 0x08055B74 (+0x77E), 0x08055BB0
(+0x786): stage bitsets; 0x08055CA4 (+0x7E7): menu flags (bit1 Friends/Collection/Continue, bit2
Stage Select; main menu 0x08002DDC). tools/gfx/qa/unlock.py writes them at the title screen.
