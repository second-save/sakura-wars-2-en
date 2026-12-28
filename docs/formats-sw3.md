# Sakura 3 formats (scripts: see status.md)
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
## Voiced lines (ADVDATA/LIPSYNCn.LIP, `tools/sw3_lip.py`)
A message with a voice (`1200` in the script, voice number before it) shows the text of this file, not the script's. ~870 lines exist only here (battle shouts, casino, hub, scenes whose script string is empty): `text/sw3/lip.tsv`. The program sets aside 0x57800 bytes, so letters are written with one byte.
Sakura 4 has four files (0x577fc bytes each). Where the script holds only the first letter or other words than the recording, `lip.tsv` has the recorded line and wins (compare: `tools/lipdiff.py`).
**Memory:** a script unpacks into 0x48000 bytes and LIPSYNC follows directly: a longer script destroys the voiced texts (garbage cells in voiced lines). So dialogue is stored in one byte per letter, equal texts once (`sw3_db.ROOM` is asserted), and the typing routine counts the one-byte blank ` (`sw3_exe.typing`): English appears word by word.
## Lists of answers
`8c117df0` centres them by the number of characters; `sw3_exe.WIDTH` replaces the count by the real width.
## Modes
Table at `8c22850c`, 64 bytes each: +0 parameter, +4 module (0x18 scenes, 0x19 battles), +8 preloads, +38 name ("Slg Main(G01)"). `tools/sw3_warp.py` copies a battle's entry over "Adv Main (game)".
## SYSLIST.AFS (`tools/sw3_sys.py`)
Modules 100 (options; the NUL at 0x2692 is used as an empty text), 101 (memory card help), 102 (file list) hold texts; 130-137 = heads of the memory card files.
## Pictures (`tools/sw3_pic.py`, `sw3_gfx.py`, `sw3_art_*.py`)
ADCG (tiles, may be shared between places), BPV1, PVRT; layouts that can be written: 1, 13, 9, 3, 16, 4 (code book + smaller copies), 18 (twiddled + smaller copies).
## Movies (SFDDATA/*.SFD, `tools/sw3_movie.py`)
Subtitles `text/sw3/movies.tsv`; Japanese lettering only in the previews H301-H311 (redrawn) and the poem of HAN_G2 (subtitle). The build keeps encoded films in `build/cache3`.

**Ending** (`ADVDATA/ENDING.BIN`, both games; commands `26xx` = `edSetFont`, `edSetString` ..): a line of the roll sits in a record of 76 bytes with 60 of text (30 two-byte letters); `sw4_ending.module` makes the records longer and fewer. Sakura 4's ending poem and first credits are pictures 99:n at the end of `NC_ALL1.DAT` (places in `GR.IDX`), otherwise a file of portraits. `tools/sw3_func.py` prints the functions of a script; `sw3_warp.py s4 S0410:ed_main` starts at one.
## Sakura 4: columns made into rows
- Title menu: `SYSDATA/TITLEMENU.CBD`, last ten `NJSP` sprites = five entries, plain then lit; quad at tag+72 (centre x, y, w, h), uv at +48 (`sw4_art_system.layout`). Its code is `SYSDATA/SYSTEMSEQ.BIN` (base `8c6386c0`); `8c643c90` turns the pad into 3 up, 4 down, 5 left, 6 right and the menu only knows 5 and 6 (`sw4_art_system.keys`).
- Poem of the first battle: `SLG/G01/E/EV01001EFF00.BE1`, eight black covers from 0x1014, step 0xb0, four corners of 20 bytes (`sw4_art_opening.mask`).
- Pad masks: 0x80000000 A, 0x40000000 B, 0x20000000 up, 0x10000000 down, 0x08000000 left, 0x04000000 right.
