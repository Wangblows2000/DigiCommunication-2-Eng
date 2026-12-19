# Raw UI strings: pointers, fragments, overrides

`tools/ptrscan.py` -> `text/ja/ui.json`; `tools/ui.py` writes them (build step 4).

## The "39 with no pointer" (fixed, build prints `problems 0`)
- **Mission records** (0xD3xxxx..0xD7xxxx): each mission has a table of 5 pointers (title, goal,
  goal again, call, condition) right before its strings, e.g. 0xD340AC -> 0xD340C0.. The scan
  skipped them because the "inside a compressed MCM" test used `last section + 0x1000` as the
  record end, which swallowed the small raw tables that follow small MCMs. Now it uses the real
  stored end (`Record.stored_end()`): 377 of 391 strings have pointers (was 319), 29 of the 39
  are relocated like any other string.
- **Split strings** (`head`): ref/ui_strings.json split some strings after a digit or `%d`
  ("4" + "日以内にクリアする"); the pointer targets the run start. ASCII heads ("4", "%d", "7") are
  kept and the English appended; Japanese heads need a whole-string line (below).
- **Tails** (`part_of`): 0xD61B04 is the end of 0xD61ADA's string; the run is written by 0xD61ADA.
- **In a script record** (`in_mcm`): 0xD2F4EB is text inside DSC record 0xD2F428; the script
  rebuild owns it.
- **Duplicates**: 0x9679C / 0x967EC were listed twice (with and without the leading spaces);
  ptrscan keeps the full one.

## ui.zzzfix.tsv (whole-string lines; nothing shortened)
| id | why |
|---|---|
| 0x11A95C, 0xD352E4, 0xD44202, 0xD46868, 0xD520BE, 0xD5588E | the pointer targets a Japanese head ("お店を棚10", "相手より150", "ルーレットを3", "１日で1000", "ルーレットを5", "相手と4") the translators never saw; their tail-only lines would have printed "相手より1500,000 yen more". Whole condition translated from the full Japanese, same wording as the tail line. |
| 0xD61ADA | the string runs on to "∞コスト、呪いを使わない" (ref cut it at 0xD61B04): full list of the card names, glossary spellings (Infinite Cost, Curse). |
| 0x9679C, 0x967EC | staff roll: the kept entry has 4 full-width leading spaces like its neighbours; the English got the same 8-space indent as the other cast names. |

Mission goal (shown with SELECT in the card phase, e.g. "30 people / Draw them in a day!") is
drawn by the battle HUD in the 6x12 VWF font: work/qa/engine3/long/x_SEL.png.

## Fonts per UI string
Not mapped string by string. Seen so far: mission goal banner (h6x12, VWF), map header (h6x12),
staff names (h6x12), name entry field (h6x12, VWF). The only 8x8 consumer is the name-entry grid
(MFM 0xDD6808, tools/nameentry.py).
