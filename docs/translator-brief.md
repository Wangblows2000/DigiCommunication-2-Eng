# Translator brief

You translate `work/tl/batchNN.json` (records of game messages, in play order) from Japanese
into English. Source: the Japanese only. Never use Korean or any other translation.

## Voice and accuracy (top priority)
- Faithful to the Japanese: same meaning, nuance, tone, character voice, humour, wordplay.
  Natural, idiomatic English, but do not add, drop or invent meaning. No Americanized slang,
  no padding ("totally", "like", "gonna", added jokes). Keep it close to what is said.
- A pun that cannot survive literally: keep its punch with a close English equivalent, and flag it.
- Verbal tics: when the Japanese line ends in にょ / にゅ / ぴょ / ゲマ / によ / ゲバ, the English
  sentence ends ", nyo" / ", nyu" / ", pyo" / ", gema" / ", nyoh" / ", geba" (before ! ? ...).
  Only where the Japanese has it; never add one. Names and terms: `glossary.md` exactly.
- Ambiguous subject/object, unclear joke, unknown reference: choose the reading the
  surrounding lines support, and write the line id and a short note to your flags file.

## Format
- Tokens must survive unchanged: `$0`..`$4` (names/values filled in at run time; `$2` and `$3` are
  often a shop or staff name), `%s`, `%d`. Same count as the Japanese.
- No line breaks for box fitting: a build tool word-wraps. Write `\n` only where the Japanese
  breaks on purpose: a header line (`【成功】\n...` -> `[Success]\n...`), a list, or a speaker pause
  between two separate utterances. A Japanese break in mid-sentence is box fitting: drop it.
- Characters: printable ASCII only, plus `♪` `♥` `☆` `×` `←` `→` `↑` `↓` where the Japanese has them.
  `…` -> `...`, `～` -> `~` (only for a drawn-out voice), 『』「」 -> `"`, 【】 -> `[` `]`.
  Full-width digits/letters -> ASCII. No curly quotes, no em dashes.
- Length: the box fits about 16 characters x 6 lines per page and pages automatically, so
  length is not hard-limited, but be concise: about 2.2 English characters per Japanese
  character is typical. Single-word labels stay single words.
- Identical Japanese lines get identical English.

## Output
Write `work/tl/out/batchNN.tsv`: one line per message, `id<TAB>english`, with a line break inside
the English written as the two characters `\n`. Every id in the batch, in order. Write it with
the Write tool (in several part files `batchNN.p1.tsv`, `.p2.tsv` ... if long; the merger reads
them in name order). Flags: `work/tl/flags/batchNN.tsv`, `id<TAB>note`.
Then run `python3 tools/tlcheck.py NN` and fix every error it prints until it exits 0.
Read `work/tl/batchNN.ja.tsv` (same ids, `\n` escaped, `# record` separators) in parts (offset/limit): whole-file reads above ~4 KB return a stub.
