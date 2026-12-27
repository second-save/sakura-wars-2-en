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

## Sakura Wars 3 extras
- Forms: `dlg` = 3 lines of about 36 characters: aim for 95 characters or less. `label` = ONE short line (an answer, a place, a command, a quiz answer): up to 34 characters, less when the
  Japanese is very short (the checker tells). Item notes and tutorials are `dlg` too: use `|` where the Japanese makes a list.
- Letters allowed besides ASCII: é è ê ë à â ç ô î ï û ù É À Ç Î, for French names and words as spelled in the glossary (Grand Mère). Parisians may drop in a French word (Bonjour,
  Monsieur, Mademoiselle, Merci) where the Japanese does; don't add more.
- `@c9`, `@c10` = colour changes: keep all, in the same order, around the same words. `%xt2`, `%t1`, `%s032` = a name or number put in by the game: keep them exactly.
- Speakers are exact when given. `#36` = an unnamed minor character. Empty speaker: Ogami's answers, narration, or a line whose speaker you must tell from context.
- Lines of one scene follow in script order, but branches (each heroine's version, right and wrong answers) follow each other without a mark.
- Read `docs/synopsis-sw3.md` and in `glossary.md` the policy, the cast and all "Sakura Wars 3" sections; use the sections of 1 and 2 when the Imperial Capital's people or places come up.
- Coquelicot and Iris are children, and Erica (16 in the script), Glycine and Hanabi are teenagers: no sexualised wording about any of them (shower-room and changing gags, swimsuits, peeking, remarks on
  bodies). Keep the story beat (he blunders in, gets scolded, is embarrassed) and make the wording innocent or slapstick; report the ids as `CHANGED: id`. Lobelia and Grand Mère are adults: tease as in the Japanese, never explicit.

## Sakura Wars 4 extras
- Everything under "Sakura Wars 3 extras" applies (same forms, same letters, same codes: `@c9`, `@c0`, `@c10`, `@c12`, `@c14`, `%xt1`, `%t1` kept exactly as they stand), with `docs/synopsis-sw4.md`.
- In the tile game a sentence is often cut over two or three ids: make the pieces join up. `@9` or `@10` without the c, `@@`: a slip of the makers; leave the stray sign out and keep only the proper codes.
- Many scenes exist once per heroine with nearly the same words from Ogami: word his lines alike, let hers differ.
- Children (Iris, Coquelicot, Leni) and teenagers (Erica, Glycine, Hanabi): "bride", nights in his room, beds, baths stay innocent or slapstick; report `CHANGED: id`.
- The speaker given is wrong now and then where a scene branches (Ogami's words under a heroine's name, or the reverse): trust the way of talking.

## The Struggles of Ichiro Ogami (og) extras
- A light slice-of-life comedy after Sakura Wars 2: the Imperial Theater prepares the play "The Scarlet Lizard" (Sumire as the phantom thief, Kohran as Kid Red). Sumire pretends her foot is hurt, the Boss of the
  stage crew walks out over the fallen pillar, the script isn't finished; Ogami runs errands and calls on everybody.
- Forms: `dlg` = 3 lines of about 36 characters: aim for 95 characters or less. `label` = ONE line of at most about 34 characters (most are Ogami's possible answers, followed further down by his full sentence or the reaction:
  word them so that they match). Letters allowed: ASCII and ♪. Pictographs in the Japanese (🔅💡) are left out.
- Tags `{c13}` `{c0}` `{c1}`.. (colour on / off) and `{f2}` `{f624}`: keep all, same order, around the same words.
- Pun: カンナ is a carpenter's plane and Kanna's name (M04:272-279, she comes running because she heard her name): find something that works in English.
- Iris and Leni are children: nothing suggestive.

## Sakura Wars Online extras (`on`)
Sakura Taisen Online (Teito and Paris versions, 2001): a chat park with card games, mahjong, a room to decorate and a character editor. No story. Players are members of the Flower Division under their own
name. Everything above on names, voices, honorifics and the children/teenagers applies; read `glossary.md`. Input `text/on/batch/*.tsv`, output `text/on/en/*.tsv`, check: `work/venv/bin/python tools/batches.py check on v03`.
Letters: plain ASCII only (no accents: "Grand Mere", "Theatre"), every letter takes ONE cell, there is no proportional font. Never edit files other than your own `text/on/en/` ones.
### Voice files `vCC.tsv`: `id <TAB> game + situation <TAB> Japanese` (first line `==` names the character who speaks)
- Shown in a small bubble over the figure's head: **2 lines of 12 letters**, wrapped by the tool at blanks (`|` = forced break). So 24 letters at the very most, usually 15-20, no word over 12 letters.
  Short, natural exclamations in the character's own way of talking. This is the whole charm of the game: Kanna must not sound like Hanabi. Rephrase freely, keep what happened in the game.
- The situation number means the same moment for every character: e.g. koikoi 00 call "Koi-koi!", 01 "Stop!"; poker 00 bet, 02 call, 03 fold, 07 check; mahjong 00 ron, 02 pon, 03 kan, 07 tsumo; daifugo 00 out, 02
  counter-revolution, 03 pass, 07 revolution. The chat part (120+) has greetings, thanks, leaving, coming back, changes of sign / door / leader, remarks on results. Look at your other characters' lines of the same number when a line is unclear.
- Fixed calls, same for all unless the Japanese itself differs: Koi-koi! / Stop! / Bet! / Call! / Raise! / Fold / Check! / Ron! / Pon! / Chi! / Kan! / Tsumo! / Riichi! / Furiten / Tenpai / Noten / Dora / Pass! / Revolution!
  / Counter-revolution = "Reversal!" (大貧民・大富豪: Daifugo; 大富豪 Tycoon, 富豪 Rich, 平民 Commoner, 貧民 Poor, 大貧民 Beggar) / われめ = "Wareme" (doubled wall) / 親 dealer / 役 hand / 黒子 = Stagehand (a computer player) / 看板 sign / 名刺 card / 開放 open the door.
- `……` alone = `...`. ♪ is allowed.
### Other files `mNN.tsv`: `id <TAB> CxR <TAB> Japanese`
- C x R = letters per line x lines of the window. One-line texts may be a quarter longer (at least 10 letters); the checker tells. `|` = new line; `/` in the Japanese = padding that breaks the line: write `|` or let it be one line.
- A number of 14 digits/letters (or 4 digits) at the start of a text is for the program: copy it exactly, then the text directly after it. `%s %d %5.0f` stay, same order. Do not copy padding blanks around centred names.
- Kinds: menus, help, network messages, items of furniture and clothes, hairstyles, chat phrases, trigger words of the chat (many spellings of the same shout: each needs its OWN different English spelling, small variants like "Yay" / "Yaay" / "Yay!"),
  adjectives + nouns that are combined into a nickname or a "who / when / where / did what" party sentence (each list must fit grammatically in front of / after any entry of the other lists), prefectures, names of game characters (use `glossary.md`), staff names (Given Family).
- Texts ending cut off or continuing in the next id: make the pieces join. Same Japanese = same English. Technical names (open dice, PHS, ISP ...) stay. "Guruguru Onsen" = "Guruguru Onsen"; 温泉ネットランド = Onsen Netland; ばりばりタワー = Bari-Bari Tower.
- Consistent words: Card (名刺), Room (マイルーム My Room), Lobby (大広間 Great Hall), Notebook (手帳), Save File, System File, Memory Card, Register, Log in, Disconnect, Tournament (大会), Tower, Points, Parts, Edit Character.
