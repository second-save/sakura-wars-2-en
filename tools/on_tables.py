"""Online: result tables of the notebook and chat phrases with number codes (text/on/tables.txt) -> text/on/en/tables.tsv. Every piece between two codes keeps its number of cells."""
import re, unicodedata
from batches import fold
from on_text import ROOT, cells
W = dict(l.split('=') for l in '''現在のゲーム数=Games so far
現在のポイント=Points so far
順位=Rank
詳細成績=Details
ツモ=Tsum
ロン=Ron
振込=Dealt
最高得点=Best score
平均得点=Average score
勝率=Won
負け率=Lost
フォールド率=Folded
１試合最高チップ数=Most chips in game
１試合平均チップ数=Average chips
高い役リスト=High hands
５カード=Five of a kind
Ｒ・Ｓ・フラッシュ=Royal straight flush
Ｓ・フラッシュ=Straight flush
４カード=Four of a kind
１試合最高得点=Best score in a game
１試合最低得点=Worst score in a game
１試合平均得点=Average score a game
チャレンジ成功率=Challenges won
犯人検挙率=Culprits caught
予想的中率=Right guesses
最短逮捕ターン=Fastest arrest
平均逮捕ターン=Average arrest
シングルゲーム数=Single games
シングルポイント=Single points
累計ゲーム数=Total games
ネット合計=All online
パーク=Park
タワー=Tower
スタジアム=Stadium
開催中のタワー成績=Current tower
タワーゲーム数=Tower games
タワーポイント=Tower points
タワー終了日=Tower ends
犯人成績=Culprit
犯人ゲーム数=Games as culprit
逃走成功率=Escapes
役満回数=Yakuman
スキル経験値=Skill
おはようございます=Good morning!
お久しぶりです=Long time no see!
よろしく　　お願いします=Let's have a good game!
ルールはおまかせします=You pick the rules.
ルール変更　いいですか？=May I change the rules?
おめでとう　　ございます=Congratulations!
ありがとう　　ございます=Thank you very much!
どういたしまして=You're welcome!
もう一勝負　どうですか？=How about another?
また　遊びましょう=Let's play again!
おやすみなさい=Good night!
お疲れさまでした=Thanks, good games!
名刺交換いいですか？=Trade cards with me?
いただきでーす！=Mine now!
勝利のポーズ決め！=Victory pose!
回=x
点=p
％=%
ﾀｰﾝ=trn'''.split('\n'))
W.update({'%s位' % j: '%s:' % (i + 1) for i, j in enumerate('１２３４５６')})
W.update({'１位': '1st', '２位': '2nd', '３位': '3rd', '４位': '4th', '５位': '5th', '６位': '6th'})


def table(t):
    t = t.rstrip('\n'); chat = re.match(r'(?:[\ue000-\uf8ff]+[0-9a-f]+){3}', t)
    if chat: L = fold(W[t[chat.end():]], 12); assert len(L) < 3, L; return chat[0] + ''.join(x.ljust(12) for x in L[:-1]) + L[-1]
    out = ''
    for x in re.split(r'([\ue000-\uf8ff]+|(?<![0-9])000[0-9](?![0-9])|%[*\d.]*[a-z](?:%[*\d.]*[a-z]|[./]%[\d.]+[a-z])*)', t):
        k = x.strip(' ')
        if k and re.search('[^\x00-\x7e\ue000-\uf8ff]', k):
            n = sum(1 if unicodedata.east_asian_width(c) in 'HNa' or ord(c) < 128 else 2 for c in x); e = W[k]; assert len(e) <= n, (e, n, x); x = e.ljust(n)
        out += x
    return out


if __name__ == '__main__':
    L = [l.rstrip('\n').split('\t') for l in open(ROOT + '/text/on/tables.txt', encoding='utf8')]
    open(ROOT + '/text/on/en/tables.tsv', 'w').write(''.join('%s\t%s\n' % (i, table(t)) for i, _, t in L)); print(len(L), 'tables')
