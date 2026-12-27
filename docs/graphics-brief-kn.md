# Graphics brief: Sakura Wars: Kinematron Flower Division Mail (disc kn)

A mail program. Nearly all its text is drawn into pictures. Every Japanese lettering the user reads becomes English; look and place stay (same colours, outline, shadow, plate). Read first: `glossary.md` and, for quality, `docs/graphics-brief-sw3.md` (its file formats don't apply).

## Files
- All pictures are plain `LH_MAILER/IMAGE/**/*.PVR`. `import ex; from gdi import Gdi; g = Gdi(ex.disc('kn')); d = g.read(name)`; `og_adc.sheets(d)` -> [(offset, RGBA array)]; `og_adc.encode(bytearray, offset, array, palette)` writes back (read its docstrings). File lengths never change. Run Python with `work/venv/bin/python`.
- Contact sheets of all 602 pictures in file order: `work/knp/00.png`-`14.png` (42 each, shrunk). Look at the full-size picture before you redraw it.
- Most pictures are sets of pieces: the program cuts rectangles out of them and we don't know the rectangles. So each text block stays inside the place its Japanese had (ink box plus at most 3 dots, never into a neighbour), keeps its lines on the
  same baselines and its alignment (centred stays centred on the same axis, left stays left). Lines that belong together in one block may share their words out freely. Button icons (+, A, B, L, R) stay exactly where they are.
  Same text in normal / selected / dark versions: same position to the dot.
- Too narrow: shorten the wording, then a condensed face, never below a height that reads well on a TV (about 14 dots for capitals in 640x480; the original's size when that is smaller).
- The backgrounds of many pieces are transparent or one flat colour: redraw the plate, no leftover of the Japanese.

## Words
Yes / No; Choose; A: Confirm -> "Confirm", B: "Back" ("Go back to the previous screen" when there is room); mail = "mail" (a letter: "mail", many: "mail"); 便箋 letter paper; スタンプ stamp; アルバム album; アドレス帳 address book; 差出人 From; 宛先 To; 題名 Subject; 日付 Date;
新規 New; 受信 Receive; 送信 Send; 返信 Reply; 転送 Forward; 削除/消去 Delete; 保存 Save; 上書き Overwrite; 登録 Register; 変更 Change; メールの送受信 Send & Receive; メールを読む Read Mail; メールを書く Write Mail; ダイヤル Dial; 接続 Connect; 切断 Disconnect;
メモリーカード memory card; 拡張ソケット Expansion Socket; システムファイル system file; ポイント points; ドリームパスポート Dream Passport; イサオネット Isao.net; セガプロバイダー Sega Provider; タイトル Title. Program title: "Sakura Wars / KINEMATRON / Flower Division Mail".
Each girl speaks in her own voice as in the glossary (Kohran and Kanna casual, Orihime's stretched vowels, Leni terse, Iris childlike ...); "Lieutenant" / "Ogami" / "big brother" as the glossary says. No honorifics.
Verb-group pages (あ行 ... わ行) become the pages 1-9 with the headings from `text/kn/exe.tsv` (addresses 088da0-088f98); those texts must agree word for word with that file.
The on-screen keyboard's kana and kanji keys stay (they type Japanese); its function keys become English.
Leave: hand-written signatures, emblem 帝国華撃団, in-world signs, unused leftovers of the Hello Kitty and Love Hina versions (say which).

## Deliver
One module `tools/kn_art_NAME.py` with `pictures(read)` -> {file name: new bytes}. Running it writes check sheets (before / after side by side) to `work/kns/NAME-*.png` and asserts equal lengths and that nothing outside your text places changed.
LOOK at the sheets (pieces of at most 1500 px) and fix clipping, leftovers and off-centre text. Reuse `fonts/` and helpers in `tools/` (e.g. `og_adc.words`, `og_adc.line`); don't change shared tools. No emulator, no commits, no downloads; don't delete anything in `work/` that you didn't make.
Final message, short: files done, files left (why), NEW TERM, UNSURE.
