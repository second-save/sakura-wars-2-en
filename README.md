# Sakura Wars (Dreamcast): English translations

Fan translations of the Japanese Dreamcast *Sakura Taisen* games, made from the Japanese text with one shared glossary, so names, places and
terms stay the same from game to game.

| Game | State |
|---|---|
| Sakura Wars (2000, 2 discs) | Complete, see below |
| Sakura Wars 2 (2000, 3 discs) | Next |
| Sakura Wars 3 (2001, 3 discs), 4 (2002) | Planned |
| Ogami's story: *Oogami Ichirou Funtou-ki* (2000, 2 discs) | Planned |
| *Kinematron Hanagumi Mail* and the two *Sakura Taisen Online* discs | Planned |

## Sakura Wars
| Part | State |
|---|---|
| Story, choices, free-roaming scenes, battles, "Long Day at the Theater" | English |
| Menus, save screens, minigames (hanafuda, cooking, cleaning...), VMU screens, disc change | English |
| Movies | Subtitles, redrawn title cards and previews |
| Staff roll and end cards | English |
| Dream Passport web browser on disc 1 | Japanese |
| Signs, letters and logos inside the artwork, flashing kanji of the final attack | Japanese |

No honorifics. The text was written from the Japanese; nothing comes from the fan translations of the Saturn version.

### Applying the patch
You need your own GDI images of both discs. See the README in the zip; in short, for each disc:

```
xdelta3 -d -s track03.bin disc1-track03.xdelta track03.en.bin
```

<!-- sha1 table: dist/sw1-sha1.md -->

### Known issues
- Not tested on a real console, only in Flycast. Every story scene was proofread as text, but not every one was seen on screen.
- Movie dialogue was transcribed from sound; a few short lines are uncertain.
- Staff names are romanized from kanji; readings of less known people are guesses.

## Building from source
Python 3 with `numpy` and `pillow`, ffmpeg, xdelta3, and your own discs. `AGENTS.md` lists the commands, `docs/status.md` the state,
`glossary.md` the names.

Unofficial fan work, not affiliated with Sega or Red. No game data is distributed. Translated with AI assistance (Claude) and checked in the emulator.

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)
