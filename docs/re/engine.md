# Engine notes: records, scripts, text, free space

All offsets are ROM file offsets (add 0x08000000 for the bus address).

## Containers
**MCM** (generic resource, `tools/codec.py`):

| off | field |
|---|---|
| +0 | `MCM\0` |
| +4 | u32 total decoded size |
| +8 | u32 chunk size (0x1000) |
| +12 | u32 section count |
| +16 | u8 outer codec: 0 none, 1 RLE, 2 LZ77, 3 Huffman |
| +17 | u8 inner codec under Huffman: 0 none, 1 RLE, 2 LZ77 |
| +20 | u32 section pointers; the first points right after the table |

Each 0x1000-byte chunk of the payload is a separate BIOS block (LZ77 0x10, Huffman 0x24/0x28 with
the GBA tree layout, RLE 0x30), 4-byte aligned, back to back. The game reads a byte range of an MCM
through a generic loader (0x08069Dxx: decompress + DMA). 2,144 MCM records in the ROM.
Codecs pass `tests/test_identity.py --all`: 3,655/3,655 sections round-trip; 352 re-encode byte-identical
(our LZ77 is greedy, not Nintendo's exact matcher; a byte-identical ROM is not needed because the build
only rewrites records whose text changed).

**DSC** (script directory), directly before every script MCM:
`DSC\0`, u32 0, u32 ptr to the MCM, u32 N, u32 offsets[N+1]. Script *i* is payload[offsets[i]:offsets[i+1]].
286 DSCs. Nothing else points at a script MCM or its sections (checked: every pointer to these MCMs
is the DSC's; tables at 0xAB07xx..0xAB34xx point at the DSCs). So a grown script MCM is moved whole
(header + sections) to free space and only the DSC pointer changes.

## Script bytecode (interpreter 0x080478D8)
The selected script is copied to a heap block of exactly its size; [obj+0x44] = base, u16 [obj+0x5A] =
word index. Instructions are u16 opcode + u16 args (`tools/script.py`, ARGC table):

| op | args | meaning |
|---|---|---|
| 0 | 0 | end of script (load the next queued one) |
| 1 | 3 | speaker / face / bubble (virtual call) |
| 2, 6, 7 | 1 | scene calls |
| 3 | len + bytes | TEXT: len counts the bytes incl. NUL, payload padded to even |
| 4 | 0 | wait for button (end of a page/message) |
| 5 | 2 | |
| 8 | 6 | |
| 10 | n, t1..tn | switch on result register [obj+0x94]: jump to word index t[min(r, n-1)] |
| 12 | 1 | set result register |
| 23, 24, 28, 29, 35, 37 | 1 | |
| 33 | 1 | (arg skipped) |
| 36 | 2 | |
| 30, 38 | 0 | |
| other | | fatal (the interpreter halts) |

Choices: op 37 (show choice) then op 10 with the targets. Jump targets are word indices **relative to
the script start**, so changing a TEXT length shifts targets. The Korean patch kept every message at
its original byte length for this reason; we instead re-assemble each script and remap every op-10
target (`script.assemble`). All 284 text records parse with no unknown opcode, every switch target
lands on an instruction, and re-assembly with no edits is byte-identical. The first choice
(0xD303FC, はい/いいえ) was tested in the emulator: both scripts continue correctly
(work/qa/engine/02-03).
One DSC record (0xD2F428, profile card / erase data) uses another interpreter. Its only extra op is
9 = inline choice list: u16 9, u16 n_options, u16 len, "opt1\nopt2\0" padded even (no jump targets).
`script.py` parses and re-assembles it (OP_CHOICE), so its 17 lines + 2 choice lists are rebuilt at any
length like other scripts (no switch ops in it). All 1,776 parsable scripts re-assemble byte-identical.
Not yet seen in game (route: profile/erase-data menu).

Colour: English markup `{cN}..{/c}` (fit.py zero width, encoded as 0x0N / 0x1A). `tools/colour.py`
carries the Japanese spans to the glossary term in translated lines automatically (TERMS); lines it
cannot place are listed in build_report.json `colour`. Colour is drawn only by window classes whose
control-code virtual implements it: the story bubble, the opening bubble and the shop-board Gema box
ignore it even for the original Japanese (work/qa/engine2/c*, z_c10.png). The tutorial record
0xD31D54 run in the opening's slot (`tools/qa/swapdsc.py`, tools/qa/tutorial_tour.txt) also shows no
colour, so the colour-capable window is a card-detail/tutorial window not reached yet.
Debug warp: `tools/qa/swapdsc.py IN OUT SLOT_REC TARGET_REC` makes a script-table slot run another
record (opening slot 0xAB1E14 -> any record, cold boot).

## Text inside TEXT ops
CP932. 0x0A = line break. Inline single-byte controls: 0x01..0x07 start a colour, 0x1A ends it
(tutorial 0xD31D54, card texts). 0x8540 = heart glyph (own one-glyph font 0xDD7CF8), 0x8756 another
(0xDD7D28). **Half-width ASCII 0x20..0x7E draws from the 6x12 font (6 px per char)** in dialogue; the
Korean note "half-width = tofu" is wrong for this font path (tested, work/qa/engine/01).
Substitutions (`$0`..`$4`, `%s`, `%d`): see substitutions below.

The engine wraps by width (bubble: 16 half-width cells = 96 px) **in the middle of words**, and starts
a new page after 6 lines. The build therefore word-wraps every message itself (`tools/fit.py`).

## Substitutions
| token | value | budget in fit.py |
|---|---|---|
| `$0` | player name (name entry: up to 8 full-width kana = 16 cells) | 10 |
| `$1`, `$2` | store / staff names (from UI strings) | 12 |
| `$3` | job name | 10 |
| `$4` | mission condition text | 16 |
| `%s` | place name in goods text | 10 |
| `%d` | number | 4 |
The budgets are worst-case-ish guesses for the wrap; the engine still wraps a long name mid-line.

## Free space
0xFC0000..0xFFFFFF is zero-filled and unused (checked: no pointers into it). Text relocations use it
first, then 0x1000000..0x17FFFFF (ROM grows to 32 MiB only if needed). Graphics owns
0x1800000..0x1FFFFFF. Current build: everything fits below 16 MiB.

## Fixed-slot / choice records (Korean invariants)
`ref/build_invariants.json` marked 0xD19E74, 0xD1A2AC, 0xD303FC "fixed slot" and the shop/minigame
transition scripts 0xD60830.. 0xD7C3D4 "must stay in place". Both rules came from shifting op-10 targets
(fixed here by re-assembly) and from moving sections without the MCM header. With whole-MCM moves and
remapped targets the build rebuilds them freely; 0xD303FC and the shop scripts were played through.

## Raw UI strings
`tools/ptrscan.py` -> `text/ja/ui.json` (id, offset, bytes, in-place limit, pointer list, font).
393 strings: 319 have aligned 0x08xxxxxx pointers outside compressed data (code literal pools and
tables), 74 have none. `tools/ui.py` writes English in place when it fits, else relocates and repoints.
Strings with no pointer that are too long are listed by the build (`UI OVERFLOW`). The font per string is
not mapped yet ("unknown"); the map header (6x12) and staff names were checked.

## Numbers (money in 万 units; tools/money.py + tools/asm/money.asm)
The game keeps/prints money in 万 (10,000 yen) units. Code-built formats (not in ui.json):
| site | Japanese format | English (money.py) |
|---|---|---|
| 0x0800B3FC(dst, v) results bonus list (callers 0xB660, 0xB8BE; then "%-12s  %6s" / "%-8s  %10s") | `%d万`, `%d億%d万`, `%d億` | `3,000,000` (v*10000, commas) |
| 0x080093A0 profile card (自分のめいし) | `%2d億%04d万`, `    %4d万` | `3,000,000 yen` |
| 0x080524A4 ranking, mode 3, then `%10s点` | `%d億` + `%d万` | `3,000,000` |
| 0x08090500 mission goal (value [obj+0x14] in yen) | `%d万円稼げ！` 0x14581C | `Earn %s yen!` |
| 0x080900F4, 0x080902F8 mission goal | `1日に%d万円を、%d回稼げ！` 0x14582C | `Earn %s yen a day, %d times!` |
Entries are replaced by `ldr r2,=hook; bx r2`; the two mid-function sites call a Thumb->ARM
veneer at 0x1457E4 (old banner format space, in BL range). The banner's own numbers: docs/re/graphics-banner.md.
Formats translated by translators (ui.json, `%d` heads kept): `%d日間でより多く稼げ！`, `%d人のお客さんを入れろ！`,
`%10d点`. Mission records hold goals as plain text ("300万円かせぐ" -> "Earn 3,000,000 yen", uix.tsv).
| 0x0800B9D4 results Shop Points (g12x16 grid, 8 cells) | `%d億%d万` | `118.95M` (tools/points.py; '.'/'M' as codes 0x3A/0x3B) |
Seen on screen: results bonus list + Shop Points (work/qa/engine9/points_c.png), ranking
(engine9/tour 24-25), profile card (money 0 prints nothing). Details: docs/re/boxes.md
"Results / money / points".

## Word wrap (tools/wordwrap.py, applied by build.py; `--no-wordwrap` skips it)
Stage select (sprintf 0x94E04 at 0x080050E0) is drawn by the **bitmap drawer 0x08051914** (same
loop as the card detail window), not by the dialogue renderer 0x08070EB0 (a breakpoint there saw
one character during the whole stage-select screen). Drawer: [sp+0x30] next byte, [sp] x/y,
[sp+0x10] glyph w; at 0x08051A16 `bl 0x0806F6B4` (surface width), `cmp r4,r0` (r4 = x + w),
`ble draw`, else newline. The bl now goes (veneer 0x1457F4) to wordwrap.asm: at a space it
measures the following word (bytes 0x21..0x7F, font vtable +0x1C, + spacing [obj+0x18]) and
returns width 0 (= break) if it does not fit; the space then gets width 0 (no indent). A single
word wider than the line still breaks inside (original rule). Proof: work/qa/engine6/u/st/sheet*.png
(48 stage-select cells, none split, all <= 6 lines with "Goal:" / "EX Goal:").
**Dialogue renderer 0x08070EB0 (tools/bubblewrap.py, engine8).** fit.py wraps for the 108-px
bubble, but bubble size is per scene: op 1 -> 0x08049EFC picks the bubble image from table
0x08AB1C6C (+ style*96 + size*32 + direction*4; style from the speaker slot, direction from the
speaker offset); text surface = image size minus margins (168x144 -> 108x87; 128x88 -> 84x42, 3
lines: chapter 11 bed scene; narrower ones in the name-entry farewell). Test per glyph:
`x + w [+ [obj+0x26] when 0x08094510(char) == 0] > surface width` (0x08070F90..FC8; margin 12, in
the test only). Queue: [obj+0x28] -> u16 chars still to draw, count u16 [obj+0x2E]. The width read
at 0x08070F8A now calls (veneer 0x08040150, inside the dead banner builder) bubblewrap.asm: at a
space it measures the next word (to a char <= 0x20; SJIS like the ~ glyph counts) with the
renderer's own test and returns width 0 (= break) if it does not fit; the space gets width 0.
The engine pages by itself when lines run past the surface. Proof: work/qa/engine8/ch11/sheet.png
("Just leave me / alone, / nyo~", "I've got zero / motivation, / nyo~"), ch6/sheet.png.
Side effect: more pages in small bubbles shift input timing; tools/qa/progress.py routes still work.

## Colour {cN}
No window seen so far draws colour codes: story/opening bubble, shop Gema box, tutorial record,
detail window (codes < 0x20 skipped) all ignore them (docs/re/boxes.md, engine2 shots). The markup
stays harmless: fit.py gives it zero width and it encodes to 0x01..0x07 / 0x1A, which these windows
skip. Not yet checked: deck-edit card effect window (card18).
