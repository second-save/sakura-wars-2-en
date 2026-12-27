# Sakura 2 formats
- Compression: `tools/s8c.py` (all `*.CMP`; also members of some `*.ALL`).
- `SAKURA1/SKeess.CMP` = adventure script of episode ee, part ss (`SKCM..` = common/eyecatch). Unpacked, u32le header: [0] labels, [1] = 0x18 scene table, [2] text index,
  [3] text, [4] end (rounded), [5] = 0x580 commands. Text index: u32 count, then count-1 offsets in u16 units from [3].
  Text: Shift-JIS as u16le, `FFFE` new line, `FFFF` end. Commands are u16le: `Cxxx` immediate, `7FFE` end of command, `000n` small commands.
- `SAKURA1/SYNCnn.CMP`: lip sync per episode.
- `SAKURA2/EV*.MES` (battle events), `SYS*.MES`, `STNSYS*.MES`: u32be count, offsets; text as above; at 0x3800 a second table with lip-sync strings (`o.n.e.`), as in Sakura 1.
- Font: `FNT4B.CMP` (S8C) = u16be 0x400, 0xda0 (1024x3488), then a linear 4bpp sheet, low nibble first, 32x32 cells, 32 per row, 3488 glyphs; `FNT4B.TPL` = 16-colour ramp.
  Table of punctuation and the file names are in `1_SK2.BIN` near 0x31e00 (the font code lives there).
- Plan for English: one u16 text unit = two ASCII bytes, drawn as two narrow glyphs; the script then keeps its size.
- Exes: `1_SK2.BIN` (boot), `SAKURA1/SK2_ADV.BIN` (adventure), `SAKURA2/SLGNTSV.BIN` (battle), `SAKURA3/0000*.BIN` (minigames), `SAKURA3/CARD_HI.ALL`.
