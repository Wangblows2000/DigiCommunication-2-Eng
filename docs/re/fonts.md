# Fonts

MFM font headers: `MFM\0`, u8 3, u8 w, u8 h, u8 flags (0 = 1bpp rows, 0x10 = 4bpp), u16 count,
u16 entry size, u32 0, u32 ptr to entries. Entry = u16 big-endian char code + rows
(ceil(w/8) bytes per row, MSB = left). Getter functions at 0x08056E20.. return the headers; the text
object stores [obj+0x18] = half-width font, [obj+0x1C] = full-width font (0x080446F0: size 8/10/12).

| header | size | glyphs | role |
|---|---|---|---|
| 0xDA8DD4 | 12x12 | 6,965 (SJIS 0x8140..) | k12, dialogue full-width |
| 0xDD58E0 | 6x12 | 160 (0x20..0xBF) | h6x12, dialogue half-width (ASCII + kana) |
| 0xD83730 | 10x10 | 6,965 | k10 |
| 0xDD514C | 5x10 | 160 | h5x10 |
| 0xDD6808 | 8x8 | 198 (from 0x8145) | k8 (small kana/symbols only) |
| 0xDD61B4 | 4x8 | 160 | h4x8 |
| 0xDD7CF8 / 0xDD7D28 | 12x12 | 1 each | 0x8540 heart, 0x8756 |
| 0xD7E668.. 0xD823EC, 0xDD79D0 | 4bpp | 10-48 | digit / HUD fonts |

The JIS-Roman half-width set draws 0x5C as yen and 0x7E as an overline; the build redraws 0x7E as `~`
in all three half-width fonts (`build.py patch_fonts`). Sheets: `python3 tools/fontsheet.py 0xDD58E0 out.png`.

## Decision: ASCII in the 6x12 font, not digraphs
The brief proposed two letters per kanji cell because the Korean notes said half-width text is tofu.
Tested: ASCII renders cleanly at 6 px in dialogue bubbles (work/qa/engine/01_first_dialogue.png).
ASCII costs 1 byte per letter (digraphs 1 byte per letter too, but need a font cell per pair and a
pair table), needs no font cells, and keeps spaces anywhere. So the build writes plain ASCII.
A VWF would fit ~20-22 letters per bubble line instead of 16; it needs a renderer hook and is not done.
