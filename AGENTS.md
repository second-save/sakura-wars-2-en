# Sakura Wars (Dreamcast) English translations
Games in order: Sakura 1, 2, 3, 4, Oogami, Kinematron, Online Teito, Online Paris. Originals (`sakura-*`, `skaura-online-paris`) are never modified or committed.
Read first: `docs/status.md` (state, next steps), `docs/decisions.md` (user's rules), `glossary.md` (shared by all games).
- Python: `work/venv/bin/python` (numpy, Pillow). Disc keys: s1d1 s1d2 s2d1.. s4 og1 og2 kn ont onp (`tools/ex.py`).
- Sakura 1 build: `tools/sw1_build.py s1d1` -> `build/sw1/s1d1/disc.gdi`; run one process per disc in parallel. ~90 s after a lettering change (whole image cache is redone), fast otherwise.
- Text: `text/sw1/en/*.tsv` (script), `exe.tsv`, `mini.tsv`, `staff.tsv`, `movies.tsv`. Check: `tools/batches.py check sw1 bNNN`. Reviews: `docs/reviewer-brief.md`, `batches.py fixes|apply`.
- Test: `tools/fc.sh DISC.gdi` (Flycast, muted, own saves in `work/fc/save`), `tools/run.sh WIDTH "keys" ..`, `tools/tour.sh N "keys" WIDTH`, sheet in `work/fc/shots/s.png`. Works with the window hidden.
- Jump anywhere in Sakura 1: `tools/warp.sh s1d1 SCENE [end]`, `tools/warp.sh s1d1 m23` (movie), `g4` (minigame). Needs `work/program-DISC.state`: run `tools/progstate.sh s1d1` (and `s1d2`) after changes to the exe or font. `1004 over` on s1d2 = staff roll.
- Sakura 2: `tools/sw2_build.py s2d1 s2d2 s2d3` -> `build/sw2/`; text in `text/sw2/`; `tools/sw2_warp.py s2d2 SK0605|bN` -> `build/warp2` (New Game starts that scene); check pictures with the CLI of `tools/sw2_*.py`. Formats: `docs/formats-sw2.md`. `fc.sh` needs the BIOS in `work/fc/bios`.
- Never touch `~/Library/Application Support/Flycast`. Stop only our Flycast: `kill -9 $(cat work/fc/pid)`.
- Never push or publish without the user's say-so (GitHub org second-save).
