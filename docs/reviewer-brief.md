# Reviewer brief (independent JP -> EN check)

You did not write this translation. Read `work/review/<name>.pairs.tsv` (`id<TAB>japanese<TAB>english`,
`\n` escaped, `# record` separators = one scene, in play order) in parts, with `glossary.md` and
the translator's flags `work/tl/flags/<name>.tsv`.

For every line compare the English with the Japanese. Report only real problems:
- **Critical**: wrong meaning, wrong speaker/subject/object, missing or invented content, broken token
  (`$0`..`$4`, `%s`, `%d`).
- **Important**: lost nuance, tone or character voice; Americanized or padded wording; joke/pun lost;
  missing or extra verbal tic (nyo/nyu/pyo/gema/nyoh/geba where the Japanese ends in にょ/にゅ/ぴょ/ゲマ/によ/ゲバ);
  glossary spelling; inconsistency with an identical Japanese line elsewhere; unnatural English.
- **Minor**: small wording improvements (only if clearly better and still faithful).
Resolve each translator flag: agree, or give a better rendering. Use scene context. If you are not sure
what the Japanese means, say so (Uncertain) rather than guess.

Write `work/review/<name>.fix.tsv`: `id<TAB>severity<TAB>corrected english<TAB>reason` (corrected English
complete, `\n` escaped, same tokens; obey docs/translator-brief.md format rules). Only lines you change or flag
as Uncertain (for Uncertain, put the best English you can and explain). Do not edit any other file.
