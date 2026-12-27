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
Do not rewrite good lines to taste. Do not soften or censor. One exception, already made: lines that sexualise Iris, a child, were replaced by harmless jokes; leave those, and report any that remains.

Output: ONLY your own file `text/GAME/review/rN.tsv`: `id<TAB>new English` one per line, same markup as the sheet, printable ASCII (♪ allowed), no `....`, no double blanks. `form` dlg must fit 3 lines of 478 px (about 120 characters), choice options one line each with the same count as the Japanese.
Check it with `work/venv/bin/python tools/batches.py fixes GAME text/GAME/review/rN.tsv` (exit 0). Change no other file, run no builds, no git.
Final message (short): number of fixes by kind, new recurring decisions other reviewers should know, lines you could not settle.

## Sakura Wars 2 differences
- Width 424 px: 3 lines of about 34 letters (100 characters a box). Tags `{s2}`, `{w30}`, `{page}` stay, in the same order.
- The speaker column is often wrong (shifted, or two scenes interleaved): judge by content and way of talking. In EV/SYS files the demons are shifted (Oni-O = Kongo, Kongo = Kasha, Mokujiki = Suiko, Tsuchigumo = Mokujiki, Kasha = Tsuchigumo, Kyogoku = often Oni-Oh).
- The game inserts a dog's or heroine's name between some lines: the piece before ends with a blank or `|`, the piece after starts with its punctuation. In the fix file such edge blanks are kept.
- Answers for the player filed as `dlg` in EV files must be one short line, at most 32 letters.
- Read the last glossary section ("settled after the first pass") and `docs/notes-sw2.md`, and bring your sheet in line with them.
