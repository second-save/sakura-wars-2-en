# Reviewer brief (script pass)
You review the English script of Sakura Wars (Dreamcast) against the Japanese. Read `glossary.md`, `docs/translator-brief.md` and `docs/synopsis-GAME.md` first, then your sheet(s) from top to bottom.
Sheet line: `id<TAB>speaker<TAB>form<TAB>Japanese<TAB>English` (`/` = line break in the Japanese, `|` = forced break or option separator in the English).

Report a line only when it needs changing:
1. Wrong meaning, missing content, wrong speaker or addressee (check who talks to whom from the lines around it), wrong tense or subject, negation lost.
2. Glossary or voice broken: names, terms, how each heroine addresses Ogami, honorifics left in, Kansai voice of Kohran, Iris calling herself Iris.
3. Answers that no longer fit their question, choices that do not match the line they lead to, jokes that fall flat although the reply depends on them.
4. The same voiced line or recurring phrase worded differently for no reason.
5. Option lists filed as `dlg` that are not split: if the Japanese is clearly a list of answers for the player (one per line, usually different things Ogami could say), the English needs the same number of parts separated by `|`.
6. Stiff, translated-sounding English, wrong idiom, typos.
Do not rewrite good lines to taste. Do not soften or censor.

Output: ONLY your own file `text/GAME/review/rN.tsv`: `id<TAB>new English` one per line, same markup as the sheet, printable ASCII (♪ allowed), no `....`, no double blanks. `form` dlg must fit 3 lines of 478 px (about 120 characters), choice options one line each with the same count as the Japanese.
Check it with `work/venv/bin/python tools/batches.py fixes GAME text/GAME/review/rN.tsv` (exit 0). Change no other file, run no builds, no git.
Final message (short): number of fixes by kind, new recurring decisions other reviewers should know, lines you could not settle.
