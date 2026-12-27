# Translator brief

You translate the script of a Sakura Wars (Sakura Taisen) Dreamcast game from Japanese into English. Work only from the Japanese and your
knowledge of the series; never look up or reuse another English translation. Read `glossary.md` first (series-wide, binding), then the game's
synopsis `docs/synopsis-<game>.md`.

## Input: `text/<game>/batch/<batch>.tsv`
`id <TAB> speaker <TAB> form <TAB> Japanese` in script order, `/` = line break in the box. `==` lines name the scene file.
Speaker `?` means a voiced or battle line whose speaker isn't known: tell from the way they talk (大神はん = Kohran, 少尉 = Sumire, お兄ちゃん = Iris,
大神さん = Sakura or the office girls, 隊長 = Maria (polite) or Kanna (rough), 大神くん = Ayame, 大神！/おめえ = Yoneda).
`choice` = the options of a dialogue choice (Ogami's possible replies or topics), one option per line.

## Output: `text/<game>/en/<batch>.tsv` (Write tool)
`id <TAB> English`, one line per input id, same order, nothing else.
- `dlg`: write plain flowing text with NO line breaks: the tool wraps it. The box holds 3 lines of about 40 characters: aim for 105 characters or
  less, hard limit is the checker's. Never drop meaning to save space; rephrase. Use `|` only where a break matters (lists, letters, poems).
- `choice`: exactly as many options as Japanese lines, separated by `|`, each under 34 characters. Numeric lines (`0`, `20033`) stay as they are.
- Characters: printable ASCII plus the note ♪ only. No tabs. Straight quotes. `...` for pauses, `!?`, `!!`, `--` for a dash.

Check until it says OK: `work/venv/bin/python tools/batches.py check <game> <batch>`

## Quality bar
- This is a romantic, comic, melodramatic stage-flavoured story: lines must sound spoken by that person. Give each voice its own diction (glossary Cast
  table). Flat, neutral English for Kohran, Kanna, Sumire, Iris, Yoneda or the villains is an error, not a style choice.
- Jokes must be funny in English; a pun may change as long as the reaction lines after it still make sense.
- Translate meaning, not syntax. No "As expected of...", "It can't be helped", "I will do my best" stock renderings when a natural line exists.
- Subject and gender: work out who is meant. Ogami is he; all Flower Division members are she.
- No honorifics, no leftover romaji except names and glossary terms.
- Interjections: あ…… "Ah...", え〓 "Huh!?"/"What!?", うーん "Hmm...", ふふふ "Heh heh heh." (villain) / "Hee hee." (girls), オホホホ "Ohohoho!". A line
  that is only …… stays "...".
- A sentence can run over several ids; make the pieces join up. Lines sharing a pattern (variants of the same line) should be worded alike.
- Don't invent facts, don't explain, don't censor.

## Report (final message, short)
`NEW TERM: jp -> en` for recurring names/terms/attacks missing from the glossary; `UNSURE: id - why`; nothing else.

## Sakura Wars 2 extras
- Forms: `dlg` = 3 lines of about 34 characters: aim for 90 characters or less. `choice` = ONE option per id here (up to 34 characters). `label` = one short line (quiz
  answers, names, commands). `item` as speaker = item note.
- Tags in braces are timing codes: `{s3}` speed, `{w12}` wait, `{page90}` / `{page}` = end of a page (the text after it starts in an empty box, 3 lines again).
  Keep every tag exactly as it is, same order of pages, at the matching place in the sentence; a page tag usually ends the line.
- Speaker `?` or a name can be wrong when a scene branches: trust the way of talking (少尉さん/でーす = Orihime, ボク/flat = Leni, わ/少尉 = Sumire, あたい = Kanna).
- Quiz (SK1303): the answers must match the glossary and the wording in the questions.
