# Sakura 2 formats
- Compression: `tools/s8c.py` (all `*.CMP`; also members of some `*.ALL`).
- `SAKURA1/SKeess.CMP` = adventure script of episode ee, part ss (`SKCM..` = common/eyecatch). Unpacked, u32le header: [0] labels, [1] = 0x18 scene table, [2] text index,
  [3] text, [4] end (rounded), [5] = 0x580 commands. Text index: u32 count, then count-1 offsets in u16 units from [3].
  Text: Shift-JIS as u16le, `FFFE` new line, `FFFF` end. Commands are u16le: `Cxxx` immediate, `7FFE` end of command, `000n` small commands.
- `SAKURA1/SYNCnn.CMP`: lip sync per episode.
- `SAKURA2/EV*.MES` (battle events), `SYS*.MES`, `STNSYS*.MES`: u32be count, offsets; text as above; at 0x3800 a second table with lip-sync strings (`o.n.e.`), as in Sakura 1.
  A battle message whose first character is `０` (0x824F) is switched off: the battle program ends the talk there. Translating it freezes the game (it asks for portrait 65500.BIN, shows an error and resets).
- Font: `FNT4B.CMP` (S8C) = u16be 0x400, 0xda0 (1024x3488), then a linear 4bpp sheet, high nibble = left pixel, 32x32 cells, 32 per row, 3488 glyphs; `FNT4B.TPL` = 16-colour ramp.
  Table of punctuation and the file names are in `1_SK2.BIN` near 0x31e00 (the font code lives there).
- English: letter pairs drawn into 1,475 kanji cells (`sw2_text.py`); box 20 cells x 3 lines; choices one line, 16 cells at most.
- Exes: `1_SK2.BIN` (boot), `SAKURA1/SK2_ADV.BIN` (adventure), `SAKURA2/SLGNTSV.BIN` (battle), `SAKURA3/0000*.BIN` (minigames), `SAKURA3/CARD_HI.ALL`.
- Programs hold the exact packed size of many picture files as a constant: `sw2_sizes.py` changes it when a file's size changes.
- `.ALL` archives: members at 2048-byte marks, listed in one program as (u32 sector, u32 packed length); `sw2_screens.archive` moves a member that grew to the end.
- Pictures: tables L/S in the programs (`sw2_tab.py`), `.PAL`/`.CL` big-endian 15 bits; full screens = 32x32 twiddled 1555 tiles, 20 to a row (`sw2_bg.py`); battle loading screens 565 PVR.
- Battle interface: 1024x512 4-bit twiddled atlas inside every `M??VDP1.CMP` (`sw2_battle.py`). Two palettes: background 10 -> 13 = navy to white; background 1: 1 navy, 2 white, 3..13 metal shades, 14 black
  (`METAL`). Never blend across them. `INFONAME.BIN` = 89 name sheets, listed in every `M??DC.BIN` and `SLGGOVER.BIN`.
- Game over plates: `GOVERKV1/GOVERTV1.CMP`, 16-bit big-endian strip 352 wide at 627200; extra performances page `PBOOK_FL91A.CMP` = two 512x512 8-bit twiddled squares (`sw2_pages.py`).
- Staff roll: `SAKURA3/EDSTF.ALL` (disc 3), maps and 32x32 grey cells (`sw2_staff.py`); no set may have more than 697 cells.
- Movies: `SAKURA0/SK2MV_00..54.SFD`, 00-02 openings, 03-29 story, 30-42 machines, 43-54 previews (288x144); subtitles `text/sw2/movies.tsv`, `sw2_movie.py`.
- Script commands: code from 0x518, header [0] = first command; `0831` (after eight `Cxxx`) = who takes part, `Cstep Cbattle 0820` = battle, `0830` = end of episode, `0901` = end of preloads.
  Battles: disc 1 SK0103 b0, 0203 b1, 0207 b2, 0304 b3, 0403 b4, 0504 b5; disc 2 0605 b6, 0705 b8, 0706 b9, 0803 b10, 0805 b11, 0807 b12/13, 1006 b14; disc 3 1101/1106 b15, 1102 b16, 1104 b17, 1201 b18, 1202 b19, 1203 b20.
- Battle programs in memory: SK2_SLG 0x8cec0000, EV????? 0x8cf3e000, M??DC 0x8cf4e000 (`tools/ram.py` takes the memory out of a Flycast state, `tools/ghidra/DecompAt.java`).
- **Flycast without a BIOS (reios) hangs at every unit's turn** (files never finish loading), on the Japanese disc too. `tools/fc.sh` uses `work/fc/bios/dc_boot.bin`.
- `MGKNDATA.BIN` = packed font, then more members at fixed byte offsets (0x718, 0x5ea4, 0x8fa4) known to `0000KANN.BIN`: only the first block is rewritten, in place, the rest is kept (once lost: Kanna's minigame hung on a black screen).
- Card game (`0000DAIF.BIN`, `tools/sw2_cards.py`): sprites in `CARD_DAT.ALL` (SEGA SPR), shown from `CARD_HI.ALL` at twice the size; two 20x14 tile maps there (motto, Showdown); 166 tutorial messages at its end (0x3f1000), English in `text/sw2/cards.txt`, drawn by the program with 16 units a letter -> patched to the letter widths (`sw2_exe.cards`).
- `tools/sw2_left.py`: Shift-JIS Japanese left on the built discs, packed members included.
## Found late (28 Dec)
- S8C has small forms (header bytes 0x90/0xa0/0xb0 + kind, or `s8x`/`s4x`/`S4x`): `s8c.small()`. SK1306 (the cast's farewell, disc 3) uses one; the other small members are sprites and tiles without lettering.
- Discs and scenes: u16 table at file 0x3c354 of `1_SK2.BIN` (disc of each scene, in the order of the SKnnnn.BIN names). A scene also needs its episode's `SYNCnn.CMP`. `sw2_warp.py` renames both to SK0101/SYNC01.
- Text drawer in SK2_ADV.BIN (8cec54ea): voiced lines get one letter pair per tick of the SYNC file, as many ticks as the Japanese has letters. When the voice ends the rest is printed, except in scenes that can't be skipped, where a longer English line froze the game: branch at 0x5a3a changed (`sw2_exe.adv`), the rest now appears one pair per frame.
- Opening lyrics: `OB_D1..3.CMP`, 544x192, 8-bit, six lines of 32 (`sw2_pal.lyrics`).
- Extras ("A Long Day at the Theater", SK1302): script commands `c05d Cnnn 0860` = c015 spiricle armor directory (M91), c016 combat exercise (M92), c017 team attack directory (M93); `Cn 0863` = 0 songs, 1 films, 2 pictures/minigames (SAKURA1/OMKMODE.BIN). `sw2_warp.py s2d1 code c05d c016 0860 7ffe` starts one at once.
- OMKMODE.BIN (same on all discs, base 0x8cf80000): lists of cell pointers at 0x4e28 (62 songs), 0x56a8 (58 films), 0x5890 (21 minigames); a title = up to 12 cells of 32 px of FNT4B. English titles are strips in unused kanji (`sw2_extra.py`, `text/sw2/extras.tsv`).
- Exercises: messages in STNSYS00-03.MES (disc 2 has the real ones) and at the start of the packed M51-54LOW, M92LOW.CMP. Pictures of M91-93: `sw2_sim.py` (formats in its docstring).
