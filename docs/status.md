# Status (update at every step)
All games: film freeze fixed 2026-12-28 (`spread()` in `tools/sfd.py`: filler goes back in front of each picture); every disc rebuilt, sw1 repackaged. No files overlap on any disc (`work/overlap.py`).
Memory checked 2026-12-28: Sakura 3/4 scripts had outgrown their 0x48000 bytes (fixed, asserted, `docs/formats-sw3.md`); Sakura 1 and Oogami allocate texts by file size, so longer ones are fine. `tools/grown.py KEY=BUILD` lists files bigger than the originals.
Order of the last tests: Online, Kinematron, Oogami, 4, 3, 2; then `tools/release.py GAME 1.0` for each. The disk is nearly full: keep only the zip in dist/.
## Sakura 1: done, v1.0 packaged in dist/ (not published)
Script, exe, staff roll, lettering, movies, both discs; release zip made with `tools/release.py sw1 1.0`, patches re-applied and verified.
Seen in game: boot of both discs, menus, save/load, disc change, all 8 minigames' first screens, every battle's opening, story scenes of episodes 1-3, 8-10,
all 32 translated movies, whole staff roll, bonus mode. Not seen: item screen, team attacks, game over, every line of the script, real hardware.
Warping to 0202 (save unusable) and 0905 (empty box) misbehaves on the Japanese disc too: it is the warp, not the patch.
Unsure (from sound only): movies 008, 013-016, 021, 104, 113 (short lines), songs in 111, 112 (112 left without subtitles), 114, 115; movie 103 may have one unheard line.
Unsure (script): 0900:299b "Kinofuda", 0900:28c5 says February in March (as in the Japanese), 0801:c44d speaker.
## Sakura 2: in test
Everything is translated and built: script, battle messages, exe strings, menus, title cards, minigames, battle interface, staff roll, 55 movies (songs excepted). Build: `tools/sw2_build.py` (4 min, 90 s without movies).
Seen in game (disc 1): boot, openings, title, menus, load, scene SK0403, battle 4 (attack, special, cover, call, orders, info, talks, defeat, game over screen, retry), all 9 minigames: start screens and first moments, card game completely (menus, tutorial, a match, scores).
Jump to a minigame: `tools/sw2_warp.py s2d1 code c000 c00N c001 840 1 7ffe`, New Game (N: 1 Sakura, 2 Sumire, 3 Maria, 4 Kanna, 5 Iris, 6 Kohran, 7 Orihime, 8 Leni, 9 cards).
Seen in the emulator: battles 6 to 20 start in English (`work/sc.sh`). To see: saving, end of battle, staff roll, title cards, movies in the game, name insertion (`docs/notes-sw2.md`), minigame results. Then the release zip.
## Oogami (og1, og2): done, v1.0 packaged in dist/ (not published)
Build: `tools/og_build.py og1 og2` -> `build/og/KEY`; text `text/og/en/*.tsv`, credits `text/og/credits.tsv`, printed play script `text/og/playscript.txt`, films `text/og/movies.tsv` (`tools/og_movie.py`); pictures `tools/og_art_*.py`. Formats: `docs/formats-og.md`.
Test: `SAVE=saveog tools/fc.sh $PWD/build/og/og1/disc.gdi` (delete `work/fc/saveog` after a run stopped while saving).
Seen: warnings, title, main menu, demo, first scenes, films with subtitles, theater map, flyer minigame and its result, saving. Also seen with `tools/og_extras.py og1 [end|end2]` (test disc `build/warpog`, everything in Extras open, credits on Edit Movies): options, extras, film menus, goods, bromides, album, autographs, script reader, all 6 minigames, both credit rolls, timed choices, disc 2's boot.

## Kinematron (kn): done, v1.0 packaged in dist/ (not published)
Build: `tools/kn_build.py` -> `build/kn/kn`. Texts `text/kn/`, pictures `tools/kn_art_*.py`. Leftovers of other mailers (Hello Kitty, Love Hina) stay.
Seen: start, system file, title, all menus, stamps, paper, album, address book, submenus (L/R triggers = `k3`/`k9` in `run.sh`), letter editor. Not reachable: sending, received mail. Reading back the system file fails in Flycast on the Japanese disc too.

## Online Teito, Online Paris (ont, onp): done, v1.0 packaged in dist/ (not published)
Build: `tools/on_build.py ont|onp` -> `build/on/KEY`. Texts `text/on/en`, pictures `tools/on_art_*.py`, briefs in `docs/`. Window lines are checked against the Japanese width per window type (`tools/on_windows.py`).
Test: `work/ontour.sh ont GAME SHEETS` (save folder `work/fc/saveont` holds a registered player). Seen (Teito): title, registration, memory card, menus, all offline games (koi-koi, daifugo, poker, mahjong, special mahjong) with bubbles and result boards. Not reachable without the servers: map, notebook, shop, orders, talk show (only checked as pictures and text).
Left Japanese: Dream Passport browser, kana keyboard, insult list, debug logs.

## Later games
SW3 fonts: `SKFONT.CG` 26x26, `SKFONT2` 24x24, `SKFONT3`, `4` 22x22; linear 4-bit, 3488 glyphs in the order of Sakura 2.
SW3 scripts `ADVDATA/SCRIPT/*.SBX` (battle `*.SBN` and minigames: `ASCR`, size, then the script unpacked): header `ASCR`, u32 packed area, u32 unpacked size, u32 PRS size, then PRS data (`tools/prs.py`); unpacked `BA AF 55 CC` script: u32 [1] = string area (u32 offsets from its start, then NUL-ended Shift-JIS strings), [2] = number of strings, [3] = 24, [4] = functions (16 bytes each); `//` = new line, function names kept.
Formats seen, nothing started: SW3/4 `ADVDATA/*.DAT`, `SKFONT.CG`, `.CBD/.BC/.GDO`; Oogami `.BIN/.PVX/.PVR/.SFD`; Kinematron `LH_MAILER` PVR; Online `.DAT/.PAK/.CNK/.CSD`.
SW3 text codes: `@fsW,H` letter size, `@fmX,Y` advance, `@tN,N` position; system messages and place names are in `1ST_READ.BIN` (0x20c000-0x224000).
SW3 script code (u16): `8xxx` = number or string index, a line ends with `0001`; `WHO a b c 0 1000` = face (who: 1 Ogami, 3 Glycine, 7 Grand Mere), `STRING 0 1200` = message (speaker = last 1000). Reader/writer `tools/sw3_db.py`.

## Sakura 3: script translated and reviewed (32,404 lines, staff roll and letters included), first run fine
Done and built on all 3 discs (`tools/sw3_build.py`): script, voiced lines (`text/sw3/lip.tsv`), program and overlay texts, options and file lists, all pictures, movies (songs excepted). Formats: `docs/formats-sw3.md`.
Test: `tools/sw3_warp.py s3d1 S0203|MGTEST|EBG_VIEWER|G05` (New Game starts that scene or battle), then `SAVE=save3 tools/fc.sh $PWD/build/warp3/disc.gdi`.
Seen in game: title, memory card, main menu, options, all minigames, opening scene, battle 1 with voiced lines and an attack film. Discs 2 and 3: title and menus seen; battles 2-6 seen up to the first turn, 7-17 not seen (the jump works on disc 1 only). To see: viewer, title cards, saving, disc 2 and 3, staff roll.
Left as is: Dream Passport.

## Sakura 4: script translated and reviewed (18,800 lines), first run fine
Same engine and tools as 3: `tools/sw3_build.py s4` -> `build/sw4/s4`; texts `text/sw4` (script, exe, staff, movies), `text/sw4m` (tile game, viewer, map); pictures `tools/sw4_art_*.py`; films named `S4_NAME`; voiced lines in LIPSYNC1-4 (`text/sw4/lip.tsv`). A module short of room gets blanks of one byte (`) (`tools/sw3_mod.py`).
Test: `tools/sw3_warp.py s4 S0210|G02`, `SAVE=save4 tools/fc.sh $PWD/build/warp3/disc.gdi`. Seen: start, memory card screens, new game up to the opening credits.
