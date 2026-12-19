# Graphics status (graphics engineer, context handback 2026-12-19)

## Done
- Pipeline: tools/gfx/mbm.py (MBM/MCM read/write, tile+tilemap rebuild), gbacomp.py (LZ77/RLE/Huffman
  codecs), insert.py (`apply(rom)` + CLI; in place when it fits, else 0x1800000+ with repoint; read-back
  check), test_codec.py (all 1,258 MBM decode, re-encode sample), extract.py (all MBM -> work/gfx/ja/mbm,
  untracked; rerun it), redraw.py (JSON spec ops: fill/rowfill/pfill/tilefill/erase/copy/text with
  game MFM fonts or fonts/*.otf, rings/outline/shadow, aatext with palette ramp), gamefont.py,
  objlabels.py, peek.py, montage.py, reloc_test.py.
- Relocation proven at runtime (docs/re/graphics.md).
- Captions: 350/350 rendered (tools/gfx/captions.py, text via tlcheck.load_named('cap'), k10 Latin,
  white 14 + outline 3). Sheets work/gfx/sheets/cap_*.png. Rerun after caption text changes.
- Message screens 4/4 (gfx/specs/screens.json): backup init (runtime shot OK), comm error, waiting for
  opponent, player entry (0xACA74C: runtime not yet checked - Korean patch froze here when codec changed;
  we keep codec and Huffman width, but verify via Play with Friends -> Battle).
- Name-card screens 12/12 (tools/gfx/cardlabels.py -> gfx/specs/namecards.json): Name, Shop,
  Best Shop Points, Title, Total W/L.
- Proof: work/gfx/proof/boot_backup_init.png, title_gfxonly.png, menu_gfxonly.png (gfx_only build boots
  through name entry, title, main menu with 43 relocated chains).

## Next (in order)
1. Menu OBJ labels (31 pairs, sheet work/gfx/sheets/obj_menu.png): oval with dot pattern; synthesize
   the blank oval (fit ellipse to the sprite, fill + dots from a clean area), white text + blue outline.
   Write gfx/en/obj/<OFF>_64x32.png halves. Then card OBJ labels (46): dump palette at a card screen
   to work/gfx/pal/card.pal first.
2. Title logo 0xB36C60 + small logo 0x09CDE4 (DigiCommunication 2 / Datou! Black Gema Gema Gang).
3. Victory/Defeat, result screens, stage select headers, minigame instruction screens (text boxes:
   use game fonts k10/k12 with the screen's colours), titles list 0xB452A4, small UI, fragments
   (あなたとの勝敗 -> e.g. "Record" + "vs You"), 16x16 phrase cells (2 Latin letters per cell).
4. Raw buttons / minigame HUD / name-entry buttons / START drop: offsets in ref/KOR_STATUS.md.
5. Static sweep of remaining MBMs (work/gfx/sheets/all) for Japanese not in the 111 list.
6. Runtime shots: card screen, minigame HUD, a caption (minigame Gema commentary), friend battle.
Tile budget: tilemapped images may not exceed their tile count; keep erase rects tile-aligned when
copying background (see cardlabels.py) so tiles dedupe.

## Note for the coordinator
Another agent's commits swept tools/gfx and work/gfx (incl. savestates) in with `git add -A`; I
untracked work/gfx/{run,ja,fonts} via work/gfx/.gitignore.
