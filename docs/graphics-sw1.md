# Sakura 1: text drawn as graphics (.SPR, decoded by tools/sw1_spr.py)
16-bit images are little-endian 1RGB555 (top bit = transparent); palettes big-endian BGR. Keep image size and transparent pixels' value.

| File (SAKURA0/) | Images | Japanese | English |
|---|---|---|---|
| OP/OP_WIN | 0 | 目演 | Program |
| OP/KARAOKE | 0-16 | theme song lyric lines | lyric lines |
| OP/MSTAFF | 0 | main staff | romanized staff |
| OP/MINISAKU | 0 | サクラ大戦 | Sakura Wars |
| OP/TITLE, TL_ROGO0, TITLE_R, EC/IC* | logo | サクラ大戦 | logo: decide after the pilot |
| EC/LOAD | 0 | なうろおでぃんぐ | Now Loading |
| EC/SHINRIAD | 0-5 | 壱..六 | 1..6 |
| SYSTEM/ITEM | 0 | アイテム, 戻る | Items, Back |
| SYSTEM/OPTION | 0 | オプション | Options |
| SYSTEM/SYSTEM | 0 | システム | System |
| SYSTEM/SAVE_ADV, SAVE_SLG | 9, 10, 12 | ディスク1/2, ファイル | Disc 1/2, File |
| SYSTEM/SAVE_COM | 1-5 | セーブ ロード コピー 削除 戻る | Save Load Copy Delete Back |
| SYSTEM/SAVE_VM | 0 | ポートA-D, 開始, メモリーカードセレクト | Port A-D, Start, Memory Card Select |

| File (SAKURA3/CG/) | Images | Content |
|---|---|---|
| HANA/MC_MOJI1 | 6, 7, 8 | 回戦, 延長戦, 親 |
| HANA/MC_MOJI2 | 0-4, 5-9 | こいこい!!, や～めた！ (5 colour frames each) |
| HANA/MM_BUN, YAKU 19-30, KOIKOI/YAKU 19-30 | all | hand explanations |
| HANA/MM_YAKU, YAKU 0-18, KOIKOI/YAKU 0-18 | all | hand names, points (文), メニューに戻る |
| HANA/YAKU_END, KOIKOI/YAKU_END | 0 | メニューに戻ります。 |
| KOIKOI/CONTINUE | 0-4 | つづける？ お し ま い (4 letters: E N D + blank) |
| KOIKOI/MCCONFIG, MC_BACK, MC_MENU, MC_NAME, MC_SHOUB, TSTTITLE | all | rules, menu plates, name plates, 勝/負, title |
| MAIGO/NAME/NAME01-15 | 0 | children's names |
| SYSTEM/CMD* | all | button captions |
| SYSTEM/J_*0, J_*1 | 0 | rule text, 3 lines, 412x96 |
| SYSTEM/MM*_JI | 0 | minigame titles |
| SYSTEM/MM_FONTA, MM_PLAY, MM_TIME (13-15), MM_TIME2 (13-15) | | menu words, 分 秒 残り |
