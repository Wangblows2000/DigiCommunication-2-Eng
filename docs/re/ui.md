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

## ref/ui_manual.json (engine6; made by tools/mkuimanual.py, English in work/tl/out/uim*.tsv)
Strings no scan listed, merged by tools/ui.py (same entry format, `note` says why):
- profile card: `%s店長` 0x95518 (list label + card name row; English `%s`: `Manager %s` would
  overflow the 0x15-byte heap label with an 8-kana name), `%6d勝%6d敗` 0x95588 -> `%6dW%6dL`;
- Manager Ranking: `%2d位 %s` 0x15D664 (ldr at 0x080523C0) -> `%2d. %s`; store names are fixed
  20-byte fields in two tables of 28-byte records (0x1625E4 x20, 0x162814 x10; no pointers):
  Broccoli, Cauliflower, ... Paprika. ui:0x162832 (`リフラワー`, a fragment with a false
  pointer at 0x57ED1C in graphics data) is KEEP: the 0x162830 field covers it;
- card shop lines 0x11ABAC/C8/E4 (`人気`/`金額`/GC), `%s\n特殊効果:\n%s` 0x11AC10, `%d倍` 0x1430E8,
  six store formats `%sフラワーガーデン`.. 0xAB25D8..0xAB2764 (ASCII `%s` head);
- 67 mission strings starting with ASCII digits ("1000万円かせぐ", "10日以内にクリアする", "7日で",
  "300人"...): tools/mkuimission.py writes their English (uim.missions.tsv) in the wording of
  the reviewed lines. Their pointers are the mission tables (only pointers within 0x80 bytes before
  the string are taken; false hits in graphics data are skipped).
Ranking score (mode 3) prints `%s` only (0x15D690): the score sprite is 64 px wide and
"300,000,000 pts" was cut after "p" (ranking title gives the unit).

## Lost tails (ui.zzzzfix.tsv)
ref cut 38 strings at a digit; the English replaced only the head and the game printed e.g.
"Gamers staff's total job level:" with no number, `Dejiko's -` with no store name, job-level
gifts with no "+1". Whole-string lines now: 12 store formats (`- %s`), 16 "job level +1",
10 mission conditions, plus 9 head-split goals reworded as one sentence ("Earn more in 7 days",
"Clear within 4 days", `Earn more in %d days!`, `Bring in %d customers!`...).

## Code fixes (tools/codefix.py)
- 0x080088D8: own profile-card label copied with fixed length 13 (`My Profile Ca` + garbage) -> 16.
- Fukuwarai saved-data slot (0x0801ECFC): 点 was one SJIS glyph (literal 0x935F) at x 0x84 of a
  144-px row; now the string "pt" via the row's own drawer 0x0801EBCC (string at 0xFC1C00).
  店長 there (0xFC314, x 0x78, 24 px before the row edge) -> "You" (it marks the player's faces).

## Kept Japanese (22, `ui strings ... kept Japanese 22`)
- 0x143340, 0x143348: full-width spaces (blank padding fields), nothing to translate.
- 0x15BDE0..0x15BE8C (18): the name-entry NG-word list (compared with the entered kana name);
  must stay kana to keep matching kana-grid names.
- 0xFABF6C: kana conversion table (full-width punctuation + half-width katakana order), data.
- 0x162832: fragment covered by the ranking store-name field 0x162830 (above).
- (0xFB4168 kinsoku punctuation table, not in ui.json: data.)

## Fonts per UI string
Not mapped string by string. Seen so far: mission goal banner (h6x12, VWF), map header (h6x12),
staff names (h6x12), name entry field (h6x12, VWF). The only 8x8 consumer is the name-entry grid
(MFM 0xDD6808, tools/nameentry.py).
