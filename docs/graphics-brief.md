# Graphics brief (graphics engineer)

Goal: every Japanese lettering drawn as graphics is redrawn in English that looks like an official GBA
localization (same pixel style, palette, transparency, size, tile arrangement, alignment), and is inserted
into the ROM by `tools/gfx/insert.py`, which the main build calls.

## Inventory (Korean project data = technical reference only; ignore its Korean art and text)
- `ref/images_index.json`: 1,257 images (offset, kind linear/tilemapped, size, bpp, tiles).
- `ref/image_extraction/japanese_images/manifest.tsv` + `manifest.json`: 111 non-caption images with Japanese
  (ui_text, text_fragments, scenery_text, font_glyphs). `TRANSLATION_NOTES.md` has hard-won runtime facts
  (Korean): e.g. 0xAD093C 240x160 is codec 3 but raw tiles -> Huffman8 directly, no LZ77 stage.
  Read it in parts; it lists per-image section starts and physical slot sizes.
- `ref/captions_index.json`: 350 caption/lyric images 160x16 at 0x09F378..0x0C6424; English text in
  `work/tl/out/cap.tsv` (id cap:NNN = index; being written by a translator now — render when it exists).
- `ref/obj_labels/` (cards_spec.json, menu_spec.json, manifests): 32x32 raw card label table 0xE6D04C..0xE72B00
  stride 0x204 (46 slots), menu OBJ labels; `ref/build_invariants.json`, `ref/ui_strings.json` for context.
- Raw buttons, minigame HUD (dates 日目, 万円, 名, status labels), title logo: see KOR_STATUS.md (`ref/`, Korean,
  grep for offsets) and find any others yourself by browsing the extracted images (contact sheets).
- Container code: `ref/kor_tools/mbm.py` (MBM/MCM read, LZ77/Huffman/RLE decode, LZ77 encode). Write your own
  Huffman encoder where needed (project needs the same pipeline as the original block).

## Tools you own
`tools/gfx/` (extract.py, render/redraw scripts, insert.py) and `gfx/` (specs, `gfx/en/<file>.png` final art,
`gfx/ja/` extracted originals may stay untracked under work/gfx/). Project 1's tools are a good base:
/home/user/di-gi-charat-digicommunication-eng/tools/gfxtext.py, gfxcheck.py, gfont.py, mfmfont.py, palinfo.py
(fonts there come from that project's ROM `DiGi Charat - DigiCommunication (J) [!].gba`: k12/k10/k8 and the
narrow h6x12 / h5x10 / h4x8). Copy what you use into tools/gfx/ and adapt.

## Insertion contract
`tools/gfx/insert.py` provides `apply(rom: bytearray) -> list[str]` (log lines) and works standalone
(`python3 tools/gfx/insert.py in.gba out.gba`). Write in place when the re-encoded block fits its slot;
otherwise put the block in the graphics region 0x1800000..0x1FFFFFF (ROM grows to 32 MiB; the text build uses
0x1000000..0x17FFFFF and the old free tail) and repoint every pointer to it (find them; prove with a test).
Re-encode with the original block's exact pipeline. Fail loudly if anything does not fit.

## Art rules
1. Same size, palette, mode; index 0 transparent; 4bpp tiles keep one 16-colour bank per tile; tilemapped
   images must not need more unique tiles than the original slot allows.
2. Erase all Japanese completely; no leftover strokes or smears.
3. English legible at 1x; outline/shadow like the original; centred like the original; nothing clipped.
4. glossary.md spellings exactly; Title Case for labels. English already in the art may stay.
5. Translate from the Japanese in the image (read it yourself; flag any you are unsure of in
   `work/gfx/flags.tsv`). Faithful, not Americanized.
6. Look at every result zoomed beside the original (contact sheet per group in work/gfx/sheets/).

## Proof
Build a ROM with only your graphics applied (`python3 tools/gfx/insert.py rom/<orig>.gba build/gfx_only.gba`),
boot it cold in gbarun (`tools/gbarun/`, see the binary's usage; addresses need a 0x prefix), and screenshot the
title, main menu, a card screen, a minigame HUD and a caption. Fix anything wrong at runtime.
