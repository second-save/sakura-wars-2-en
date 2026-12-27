# Sakura 3 formats (see also status.md until this file is complete)
Ghidra: `GP=work/ghidra4 tools/dec.sh sw3 OUT.c ADDR|in:ADDR|ref:ADDR`, `1ST_READ.BIN` at 8c010000 (addresses without 0x).
## Text drawing (1ST_READ.BIN)
- `8c0f287c(obj, text)` parses every message: Shift-JIS pairs -> `8c0f2f44(obj, code)`, `//` or 0x0a -> new line `8c0f2e10`, `@c` colour, `@fs` size, `@fm` advance, `@fi` offset, `@lm/@li` line, `@s`, `@t` position, `@x` clear; other single bytes are skipped (free for ASCII).
- Grid of 14-byte cells: +0 code, +2 w, +3 h (bytes), +4 +6 offset, +8 +10 advance, +12 colour. obj: +18 cells, +1c lines (8 bytes: x, y, advance), +20 columns, +22 rows, +24 first row, +26 column, +28 row, +2a colour, +2c/2d size, +2e/30 advance, +36/38 offset.
- Grids are created by `8c0f24b0(size 92, columns, rows)` -> `8c0f254c` from 7 places only (dialogue 16x4, 32x1 ..); `8c0f300c` draws them, position from the advance of each cell. `work/s3calls.py ADDR` lists the calls of a routine.
- `8c10ca9c` types messages: counts Shift-JIS units (limit per step at obj+68), `&..&` = command inside the text, `*` = wait; other bytes pass uncounted.
- Plan for English: letters = the font's own full-width codes (one cell each, glyphs redrawn left-aligned); patch `8c0f2f44` (advance from a width table x size / 26), `8c0f254c` (columns x3), typing count x2-3. No letter pairs needed.
## Battle cards (SLG/Gnn/CMAPnn.GRCT, SLG/UNITS/*.BC)
- `GRC1`: the n-th `CSBD` in it normally belongs to the n-th `BPV1` of the file. A CSBD holds `NJSP` sprite groups: tag, size, +8 header size 40, +c number of quads, header (position, scale), then quads of 40 bytes from tag + 8 + 40: +0 0x2540000T (T = texture number in the BPV1), +4 x, y, w, h (floats, x y = CENTRE on the screen), +14 order, +18 centre .5 .5, +20 four colours, +30 u0 v0 u1 v1 (0..1, x 128 = pixels).
- Card sheet 128x128, all pieces edge to edge (no overlap), sheet rectangle -> screen: name (0,0 96x24) -> 180,80; machine (0,24 112x24) -> 172,108; special attack 208 wide from 100,328 = (112,24 16x24) + (0,48 64x24) + (0,72 64x24) + (0,96 64x24); face (64,48 64x80).
- Ogami with several moves: texture 0 name (0,80 96x24), machine (0,104 112x24); texture 1 (0,0 104x24) -> 100,328 shared by all moves + (0,24n 104x24) -> 204,328 for move n.
- UNITS/*.BC, chunk `BTLA`: number of parts, their offsets from +8; the first BPV1 = full name in the cut-in, 3 rows of 128x32 that continue each other (384x32), text from x = 16. No sprite table in the file (the program places it).
