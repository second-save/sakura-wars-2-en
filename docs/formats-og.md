# Oogami (og1, og2): formats
Program `1ST_READ.BIN` at 8c010000 (Ghidra: `GP=work/ghidra4 tools/dec.sh og OUT.c in:ADDR`). Both discs hold the same files except films and voices.
- Text: `M00..M07.MTB` (chapters), `MP3.MTB` (prologue again), `MMR.MTB` (developers' test menus and drafts, left Japanese): `tools/og_text.py`. Bytes: 0x-7x + byte = letter (high digit = mouth shape, 12 bits = cell in the
  font pages `Mxx_0000..7.PVR`), 8x nn speaker and face, 9x-cx colour, dx frames per letter, f0 / f1 whole / half blank, f2 clear, f4 wait, f6 nn / f7 nnnn go on in message n, f8 nn / f9 speed, fa / fb pause, fe new line, ff end.
- Text object (0x54 bytes + 8 per letter: x, y, colour, page, u, v): made by 8c0185c0(texlist, font record 8c06e940 + chapter * 20, letters), message chosen by 8c018570, typed by 8c018674, one letter by 8c0184f8, drawn by 8c0181fa.
- English (`tools/og_engine.py`): letters 0..95 in pages 0 and 1, 8c0184f8 rewritten to advance by a width table (over ADX error texts at 8c10b954), line length counted in dots, room for 120 letters (names and answers 40). Typing speed is
  set so that a line takes as long as the Japanese one; mouth shapes follow it.
- Pictures: `tools/og_adc.py` ("adc\x1a" groups of quads and frames in `*_A.BIN`, textures in `*_B.BIN`, palettes PVPL after the texture). Brief: `docs/graphics-brief-og.md`.
- Build: `tools/og_build.py og1 og2` -> `build/og/`; `--marker` fills untranslated lines.
- Script contents (Extras): list code at 0x8c023cfe (place of the 14 lines) and 0x8c0242e8 (pad, pen, scrolling); it ran in columns of 45 dots, `og_engine.rows` makes rows of 24 with Up/Down. Sprites come from a table at 0x8c0621bc (x, y, z, group, frame, flags; 16 bytes). Lines are clipped at about x = 510.
- `GAME05_B.BIN` holds two sheets twice (0 = 12, 2 = 3) and the game shows the first copy: a translated sheet must replace both. No other file has such pairs.
