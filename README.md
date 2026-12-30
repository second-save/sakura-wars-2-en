# Sakura Wars 2: Thou Shalt Not Die — English translation (Dreamcast)

A fan translation of *Sakura Taisen 2: Kimi, Shinitamou Koto Nakare* (Sega / Red / Overworks, Dreamcast, 2000), サクラ大戦2 ～君、死にたもうことなかれ～. **Version 1.1**, 3 discs.

Ogami returns to the Imperial Theater, now with Orihime Soletta and Leni Milchstrasse in the troupe, as the Black Demon Society moves against the capital.

![Sakura Wars 2: Thou Shalt Not Die in English](docs/media/sakura-wars-2-en.gif)

| | | |
|---|---|---|
| ![](docs/media/01_program.png) | ![](docs/media/02_oni-oh.png) | ![](docs/media/03_villains.png) |
| ![](docs/media/04_strategist.png) | ![](docs/media/05_film.png) | ![](docs/media/06_minigame.png) |
| ![](docs/media/07_three.png) | ![](docs/media/08_card-game.png) | ![](docs/media/09_save.png) |

## Translation status

| Part | Status |
|---|---|
| Story, choices, battles, combat exercises, "A Long Day at the Theater" | English |
| Menus, save screens, all nine minigames, card game, directories, memory card screens | English |
| Movies | Subtitles, redrawn title cards, lyrics of the opening song |
| Staff roll and end cards | English |
| Other songs | Not subtitled |
| Title and card game logos | Japanese |
| Dream Passport web browser on the disc | Japanese |
| Shop signs, posters, seals and emblems inside the artwork | Japanese |

No honorifics. One glossary keeps names, places and terms the same in all eight Dreamcast games of the series. This is a new translation made from the Japanese text of the Dreamcast version. Nothing comes from the fan translations of the Saturn version.

The other games: [Sakura Wars](https://github.com/second-save/sakura-wars-1-en), [Sakura Wars 3](https://github.com/second-save/sakura-wars-3-en), [Sakura Wars 4](https://github.com/second-save/sakura-wars-4-en), [The Struggles of Ichiro Ogami](https://github.com/second-save/struggles-of-ichiro-ogami-en), [Kinematron](https://github.com/second-save/sakura-wars-kinematron-en), [Sakura Wars Online](https://github.com/second-save/sakura-wars-online-en).

## Applying the patch
You need your own copy of the game as GDI. On each disc only the last data track changes:

| track03.bin | Japanese SHA-1 | patched SHA-1 |
|---|---|---|
| Disc 1 | `ac45d4563d8777cef55bedaf0d1c565b4d2a0b5f` | `f5dfc5ec7c1ff2298457c723a0445f3530ff4937` |
| Disc 2 | `ef81038b0bfa8a86e80240031cae0c638275a38c` | `9ffd0db8c8c0918bc009f2357ab8f1679f28b29a` |
| Disc 3 | `9b3a19f48495a0b0bcded931371228179b8b3ec9` | `ab63d6921cf8aea53dc43b4b7fdcb8502ae00dba` |

Download the zip from the [Releases page](https://github.com/second-save/sakura-wars-2-en/releases/latest) and apply it with [xdelta3](https://github.com/jmacd/xdelta) or [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher):

```
xdelta3 -d -s track03.bin disc1-track03.xdelta track03.en.bin   # Disc 1
xdelta3 -d -s track03.bin disc2-track03.xdelta track03.en.bin   # Disc 2
xdelta3 -d -s track03.bin disc3-track03.xdelta track03.en.bin   # Disc 3
```

Put each new file in place of `track03.bin`, under the same name, and keep the `.gdi` and the other tracks. A checksum error means your image is a different dump.

## Known issues
- Tested in the Flycast emulator only, not on a real Dreamcast. It was checked by jumping to scenes and battles, not by playing from start to finish. If a line overflows, reads wrong or a scene misbehaves, please open an issue with a screenshot.
- Battles were watched at their start; the end of most of them was not seen, nor were the opened entries of the directories and the harder combat exercises.
- The two page tabs of the picture list still carry the kanji for 1 and 2.
- Movie dialogue was transcribed from the sound by machine; a few short lines are best guesses.
- Staff and voice actor names were read from kanji; readings of less known people are guesses.
- A few suggestive lines about underage characters were reworded. No story content was removed; the voices still say the original.
- Saves from the Japanese version were not tested with the patch: start a new game.

## Building from source
This repository holds the shared source of all eight translations. Python 3 with `numpy` and `pillow`, ffmpeg, xdelta3 and your own discs; `AGENTS.md` lists the commands, `docs/status.md` what was checked, `docs/formats-*.md` the file formats, `glossary.md` the names.

Unofficial fan work, not affiliated with Sega or Red. No game data is distributed: do not ask for discs or pre-patched images. Translated with AI assistance (Claude) and checked in the emulator.

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)
