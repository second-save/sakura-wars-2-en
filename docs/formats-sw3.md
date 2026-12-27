# Sakura 3 formats (see also status.md until this file is complete)
Ghidra: `GP=work/ghidra4 tools/dec.sh sw3 OUT.c ADDR|in:ADDR|ref:ADDR`, `1ST_READ.BIN` at 8c010000 (addresses without 0x).
## Text drawing (1ST_READ.BIN)
- `8c0f287c(obj, text)` parses every message: Shift-JIS pairs -> `8c0f2f44(obj, code)`, `//` or 0x0a -> new line `8c0f2e10`, `@c` colour, `@fs` size, `@fm` advance, `@fi` offset, `@lm/@li` line, `@s`, `@t` position, `@x` clear; other single bytes are skipped (free for ASCII).
- Grid of 14-byte cells: +0 code, +2 w, +3 h (bytes), +4 +6 offset, +8 +10 advance, +12 colour. obj: +18 cells, +1c lines (8 bytes: x, y, advance), +20 columns, +22 rows, +24 first row, +26 column, +28 row, +2a colour, +2c/2d size, +2e/30 advance, +36/38 offset.
- Grids are created by `8c0f24b0(size 92, columns, rows)` -> `8c0f254c` from 7 places only (dialogue 16x4, 32x1 ..); `8c0f300c` draws them, position from the advance of each cell. `work/s3calls.py ADDR` lists the calls of a routine.
- `8c10ca9c` types messages: counts Shift-JIS units (limit per step at obj+68), `&..&` = command inside the text, `*` = wait; other bytes pass uncounted.
- Plan for English: letters = the font's own full-width codes (one cell each, glyphs redrawn left-aligned); patch `8c0f2f44` (advance from a width table x size / 26), `8c0f254c` (columns x3), typing count x2-3. No letter pairs needed.
