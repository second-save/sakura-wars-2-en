# Graphics brief: The Struggles of Ichiro Ogami (discs og1, og2)

Every picture with Japanese lettering the player reads becomes English; look and place stay as Sega made them (same colours, outline, shadow, slant, plate). Read first: `glossary.md` (policy, names, the
section of this game, minigame and menu terms of Sakura Wars 1-4) and `docs/graphics-brief-sw3.md` for the general quality rules (they apply here too; its file formats don't).

## Files
- `work/og1/` has the small files of the discs for reading. In the build: `D.read(name)`. The two discs hold the same picture files.
- Screens are put together from pieces: `X_A.BIN` = quads and frames, `X_B.BIN` = textures. `tools/og_adc.py` reads and writes them (read its docstrings). Sheets of all frames with their numbers (group.frame):
  `work/venv/bin/python tools/og_adc.py og1 'REGEX of file names'` -> `work/ogf/FILE.png`.
- `P = og_adc.Pair(a, b)`; `P.frame(g, n)` = picture; `P.box(g, n)` = x0, y0, x1, y1 from the origin (the middle of the 640x480 screen in most groups); `P.text(g, n, image, x, y, keep=, wide=)` replaces a frame;
  `a, b = P.done()` packs everything at once into the texture area that only the replaced frames used. Too little room: smaller unique area (repeat words, `og_adc.line`), a condensed font, or two lines instead of one.
  A frame has a fixed number of quads: words are joined automatically, or use `wide=254`. Frames that are one plate + lettering: `keep` the plate's quads when they are separate; otherwise clean the plate in the picture.
- Backgrounds and whole pictures: `*.PVR`, `*.PVX`, pictures inside `*.BIN` and `*.AFS`: `og_adc.sheets(data)` -> [(offset of PVRT, RGBA array)], `og_adc.encode(bytearray, offset, array, palette)`. Never change a file's length.
- Contact sheets of all plain pictures: `work/venv/bin/python work/og_pics.py og1 'REGEX'` -> `work/ogp/NN.png` (use a copy with another output folder if someone else runs it).

## Deliver
One module `tools/og_art_NAME.py` with `pictures(read)` -> {file name: new bytes}; `read(name)` gives the original bytes. Running the module writes check sheets (before / after side by side, on a background that shows them)
to `work/ogs/NAME-*.png` and asserts that lengths are equal and that every frame you did NOT touch looks exactly as before. LOOK at your sheets (Read tool, in pieces of at most 1500 px) and fix clipping, joins, leftovers of
the Japanese, off-centre text. Texts live in the module (or `text/og/NAME.tsv` when there are many). Reuse fonts in `fonts/` and helpers in `tools/`; don't change shared tools (if `og_adc.py` has a bug, report it, or fix it
only if tiny and say so). No emulator (it is busy), no commits, no downloads. Staff names: Western order (given name first), readings from the glossary, your knowledge, else the likeliest: list those as UNSURE.

Final message, short: files done, pictures deliberately left (why), NEW TERM, UNSURE.
