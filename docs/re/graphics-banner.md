# Big banner (MBM 0xD7CBC4): composer, glyph layout, English patch

Seen at the start of a card-phase turn: "あと / 300人" zooms in and fades (cold-boot route:
`tools/qa/cardphase_route.txt` lines 1-26, then 31 x `tap A 40`, then ~110 frames;
work/qa/engine5/banner/f20.png Japanese, g*.png English).

## Original mechanism
- Sheet: MBM 0xD7CBC4, resource table 0xAB0000 entry 13 (getter 0x08056BF4(12)), 448x32,
  8bpp, loaded as BG2 tiles (affine, 256x256 map at screen base 0x1F, tile 0 kept blank).
  28 cells of 16x32 (2x4 tiles): index 0-9 digits, 10 あ 11 と 12 円 13 人 14 日 15 万 16 億
  17 破 18 産 19 ま 20 で 21 サ 22 ド 23 ン 24 デ 25 ス 26 勝 27 敗.
- Text builder 0x08040144(obj, idx, &l1, &l2): two 16-byte buffers 0x03001110 + idx*32 (+16),
  filled with sprintf (0x0807A71C); bytes are cell indices, ASCII digits map to 0-9:
  - sudden death (0x08040138 low byte set): "%c%c%c" 21 22 23 / "%c%c" 24 25 = サドン / デス
  - bankrupt countdown (0x0803F740(player) != 0): 破産まで / "%c%c%d%c" あと N 日, N = 3 - count
  - else: "あと" / value + unit. value > 99,999,999: "%d%c%s" v/1e8 億; > 9,999: v/1e4 万
    (truncated: 1,234,567 shows 123万); else "%d%s". Value and unit come from the mission
    object's virtuals (+0x58 value(obj, idx), +0x60 unit(obj)). Unit strings are cell bytes:
    0x145819 / 0x145829 円, 0x145846 / 0x145863 人, 0x145848 日 (getters 0x0809065C, 0x080904D4,
    0x080902D0, 0x0808FECC, 0x080900C4).
- Line composer 0x0802402C(obj, pos, str) (called twice by 0x08023FC4: line 1 at pos.y+6, line 2
  at pos.y+10, pos.x = 9): per byte, cell rect (2i, 0)-(2i+2, 4) tiles blitted by 0x0806052C to
  x = pos.x + (12 - 2*len)/2 + 2*k, i.e. centred on tile 15 (screen centre). 0x08069F58 /
  0x08069F9C give the sheet's bitmap handles.
- A second composer 0x0807FA6C (called by 0x080072CC, a win/loss record screen, not reached):
  "%d%c" + "%d%c" with 26 勝 / 27 敗 (e.g. 3勝2敗), fixed 16-px cells, its own loop. Not patched.

## English patch (tools/banner.py + tools/asm/banner.asm, applied by build.py)
- Composer replaced (entry 0x0802402C -> hook 0xFC1500..): ASCII bytes, a per-character table
  (0xFC1800, 96 x (first tile column, width in columns)); space = blank advance of 1 column;
  bytes < 0x20 draw nothing. Same centring with the summed width W: x = (12 - W)/2.
- Text builder replaced (entry 0x08040144): "SUDDEN" / "DEATH"; "BANKRUPT" / "IN n DAYS"
  ("IN 1 DAY"); goal: line 1 = full value with commas + unit part 1, line 2 = unit part 2, e.g.
  "3,000,000 YEN" / "TO GO", "300 PEOPLE" / "TO GO", "1 PERSON" / "TO GO", "2 DAYS" / "TO GO".
  Unit strings (repointed getter literals, banner.py UNITS): `plural|line2` or
  `singular^plural|line2`. Lines are capped at 15 characters (16-byte buffers); values clamp to
  999,999,999.
- Width: the map is 32 tiles, centred on tile 15, so a line may be up to 30 columns (240 px at
  1x); the zoom-in briefly scales it ~1.4x, so keep lines <= ~21 columns ("99,999,999 YEN" = 22).

## Glyph layout the graphics agent draws (448x32 sheet, columns of 8 px; `python3 tools/banner.py`)
| columns | px x | glyph |
|---|---|---|
| 0-19 | 0-159 | digits 0-9, 16x32 each (unchanged Japanese art) |
| 20-45 | 160-367 | A-Z, 8x32 each (one column; letters may sit lower in the cell, the digits are 32 px tall) |
| 46-51 | 368-415 | , ! - . ? + (8x32 each) |
| 52-55 | 416-447 | old 勝 (52-53) / 敗 (54-55): still used by the unpatched win/loss composer; draw W / L there (16x32) |
Changing a glyph's position or width (e.g. M/W two columns wide) = edit `glyphs()` in
tools/banner.py and the sheet together. The sheet can grow to 63 columns (affine map tiles are
one byte, tile 0 blank). Proof (layout before the new art): work/qa/engine5/banner/gsheet.png
shows "300 PEOPLE" / "TO GO" built from old cell fragments at the right positions.
