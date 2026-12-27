# Status (update at every step)
## Sakura 1: done, v1.0 packaged in dist/ (not published)
Script, exe, staff roll, lettering, movies, both discs; release zip made with `tools/release.py sw1 1.0`, patches re-applied and verified.
Seen in game: boot of both discs, menus, save/load, disc change, all 8 minigames' first screens, every battle's opening, story scenes of episodes 1-3, 8-10,
all 32 translated movies, whole staff roll, bonus mode. Not seen: item screen, team attacks, game over, every line of the script, real hardware.
Warping to 0202 (save unusable) and 0905 (empty box) misbehaves on the Japanese disc too: it is the warp, not the patch. Japanese reference builds: `build/sw1/o1`, `o2`
(run with `SAVE=saveo tools/qa.sh o1 ..`).
Unsure (from sound only): movies 008, 013-016, 021, 104, 113 (short lines), songs in 111, 112 (112 left without subtitles), 114, 115; movie 103 may have one unheard line.
Unsure (script): 0900:299b "Kinofuda", 0900:28c5 says February in March (as in the Japanese), 0801:c44d speaker.
## Sakura 2: started
Formats: `docs/formats-sw2.md`. 38,744 script lines (24,477 unique, 550,000 characters) in 81 `SK*.CMP`, plus battle `*.MES`, exe strings, pictures, movies.
Next: font code in `1_SK2.BIN` (two ASCII letters per u16 unit, narrow glyphs), then marker build, extraction with speakers, batches, translation.
Files unpacked with `work/x2.py s2d1 s2d2 s2d3` into `work/s2dN`.
## Later games
Formats seen, nothing started: SW3/4 `ADVDATA/*.DAT`, `SKFONT.CG`, `.CBD/.BC/.GDO`; Oogami `.BIN/.PVX/.PVR/.SFD`; Kinematron `LH_MAILER` PVR; Online `.DAT/.PAK/.CNK/.CSD`.
