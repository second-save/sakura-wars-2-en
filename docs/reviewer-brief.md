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

## Sakura Wars 3 differences
- Text width 420 px: `dlg` = 3 lines of about 36 letters (105 characters a box), `label` = one line (answers, commands), some shorter. Codes `@c2`, `%s032`, `%t1`, `%xt2` stay. No forced breaks needed.
- The speaker column comes from the face shown last, so it is often wrong or missing (interleaved scenes, stored lines at the end of a script): judge by content and way of talking.
- Sheets are `work/rev3/bNNN.tsv` (id, speaker, form, Japanese, English); your fix file is `text/sw3/review/rNNN.tsv` (number of your first batch). Batches follow each other: read them in order as one story.
- Ten translators worked at the same time, so look above all for: the same term, running joke or quoted line worded differently (grep `text/sw3/en`), "Miss/Monsieur/Mr." used unevenly for the same person, and voices that drift.
- Coquelicot and Iris are children, Erica, Glycine and Hanabi are teenagers: lines that sexualise them were deliberately made innocent. Leave those, and fix any that remains (shower rooms, bodies, "date" for Coquelicot), so that the scene still makes sense and its lines fit each other.
- Straight quotes `"` and `'`, three dots `...`, accents as in the glossary.
- Settled: 支配人 = "Manager" when Ogami speaks to Grand Mère, "the Manager" about her; オーナー = "Madame" (Mell and Cie, also about her). Father Renault and Evian say "Monsieur Ogami"; Renault says plain "Erica". Jean is "Chief Jean" / "Chief". モギリさん from the dancers = "Mr. Ticket Taker". サルくん from Daniel = "Monkey boy".
- Settled: Lobelia's バカだからか = "Is it 'cause you're stupid?"; オペラ座 = the Opera House; 貴賓室 = VIP Room; 司会 = MC (verb: host); café, consommé with accents; Kayama's 古人日く = "As the ancients put it..."; Nadel is "she"; plural of Koubu = Koubu; shower scenes: "barge in on X in the shower room".

## Sakura Wars 4 differences
- Everything under "Sakura Wars 3 differences" applies (width 420 px, codes, speaker column, children and teenagers). Sheets are `work/rev4/bNNN.tsv`; your fix file is `text/sw4/review/rNNN.tsv` (number of your first batch), check it with `batches.py fixes sw4 FILE`.
- Seven translators worked at the same time: look above all for the same question, item note, quoted play line or repeated line worded differently (grep `text/sw4/en`, one scene comes once per heroine).
- Settled: 図書室 = the Archive; 金座 = Kinza; "The Sea God's Villa"; 想像におまかせするよ = "Think what you like."; 結婚観 = how she feels about marriage; 勝ち抜き戦 = tournament; 粉骨砕身 = work my/our fingers to the bone; 絵合わせ = picture-matching game; Leni/Maria sleepwear gag = they "sleep in uniform"; クレモンティーヌ = Clement; 決め！！ after 勝利のポーズ…… = "Victory..." + "Pose!!"; Ogami's いいっ！？ = "Whaaat!?" -> use "Whaaa!?" (docs/decisions.md).
- Bath, collar, negligee and "bride" scenes were made innocent on purpose: see that question, answer and reaction lines still fit each other.
