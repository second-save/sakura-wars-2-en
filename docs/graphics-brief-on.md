# Graphics brief: Sakura Wars Online (discs ont = "Long Days in the Imperial Capital", onp = "Elegant Days in Paris")

A chat park with card games. Both discs hold the same pictures: work from `ont`. Every Japanese lettering the user reads becomes English; look and place stay (same colours, outline, shadow, plate). Read first: `glossary.md`,
the last section of `docs/translator-brief.md` (words and names), and for quality `docs/graphics-brief-sw3.md` (its file formats don't apply).

## Files
- `tools/on_pics.py` opens every container: `P = on_pics.Pics(name, read(name)); P.S = {key: RGBA array}`; change arrays in place (same shape), `P.done()` = new file. Only changed pictures are encoded again. It also exports: `on_pics.py FILE..` -> `work/onp/FILE-KEY.png`.
- Contact sheets (shrunk to 246 px, name + number above each picture): `work/onp/NN.png` = PVM/BIN files (key `#number`), `work/onp/setNN.png` = .CSD .CSX .CNK .BP1 .CBX files (key as printed), `work/onp/pakNN.png` = PAK files (key `entry#number`, dot-separated for nested). Identical pictures appear once: treat every file that holds the same picture (compare arrays) alike.
- Run Python with `work/venv/bin/python`.
- Many pictures are sets of pieces that the program cuts out, and we don't know the rectangles. So each text block stays inside the place its Japanese had (ink box plus at most 3 dots, never into a neighbour or over a plate's edge), same baseline, same alignment
  (centred stays centred on the same axis). Words split over two pieces (a title that goes on at the edge of the next picture): draw the whole line once, then cut it at the same places. The PVM files have a window file of the same name (`.HOB` / `.CSB`) that may hold the rectangles; the sets have a `CSBD` chunk: use them if you can read them quickly.
- Too narrow: shorten the wording, then a condensed face, never below a height that reads well on a TV (about 12-14 dots for capitals; the original's size when that is smaller).
- Backgrounds are transparent or a plate: redraw the plate, no leftover of the Japanese. Furigana above mahjong hands disappears.

## Words
Texts of the program must agree: search `text/on/en/*.tsv` (ids -> Japanese in `text/on/units.json`). Logo: "Sakura Wars / Online" in the style of the original logo, subtitle Teito "Long Days in the Imperial Capital", Paris "Elegant Days in Paris". Offline = "Offline".
Game names: Koi-koi, Pair Koi-koi, Poker, Mahjong, Special Mahjong (必殺麻雀), Daifugo, Detectives (捜査課). Calls: Koi-koi! Stop! Bet Call Raise Fold Check; Ron Pon Chi Kan Tsumo Riichi, W Riichi = Double Riichi; Revolution! Counter-revolution = "Reversal!"; Pass; 8-stop.
Mahjong hands: usual English/romaji names (Thirteen Orphans, Nine Gates, All Green, All Honors, Big Three Dragons, Little / Big Four Winds, Four Concealed Triplets, Four Kans, All Terminals, Blessing of Heaven / Earth, Pinfu, Tanyao, Seven Pairs, Half Flush, Full Flush ...). Hanafuda hands: Five Brights, Four Brights, Rainy Four Brights, Three Brights, Boar-Deer-Butterfly, Moon Viewing, Flower Viewing, Red / Blue Poetry Ribbons, Animals, Ribbons, Chaff.
満貫 Mangan, 跳満 Haneman, 倍満 Baiman, 三倍満 Sanbaiman, 役満 Yakuman; 合計 Total; 翻 han; 符 fu; 点 pts; 枚 cards; あと left; 名刺 Card; 電報 Telegram; 伝言 Note; 手帳 Notebook; 決定 OK; はい Yes; いいえ No; 検索 Search; 順 (sorting) by ...; 部屋 Room; 階 F; 接続中 Connected; 接続中止 "Cancel connection"; ブロック blocks; のこり Left.
Names in lists: as in the glossary, Given Family; short name buttons = given names (Satan, Kio, Sakuya ... as in the glossary).
Leave: playing cards, mahjong tiles, hanafuda cards with their brush writing, emblems, signatures, posters, clothes, in-world shop signs that are pure decoration (say which), the kana / kanji keys of the on-screen keyboard (they type Japanese; its function keys become English), Dream Passport files (DP*).

## Deliver
One module `tools/on_art_NAME.py` with `pictures(read)` -> {file name: new bytes}. Running it writes check sheets (before / after side by side, only changed pictures) to `work/ons/NAME-*.png`. LOOK at them (pieces of at most 1500 px) and fix clipping, leftovers and off-centre text.
Reuse `fonts/` and helpers in `tools/` (look at `kn_art_*.py`, `og_art_*.py` for ready lettering functions); don't change shared tools. No emulator, no commits, no downloads; don't delete anything in `work/` that you didn't make.
Final message, short: files done, files left (why), NEW TERM, UNSURE.
