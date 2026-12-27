"""Texts of Sakura 3's overlays (minigames, viewer, eyecatch, Koubu Knuckle): sw3_mod.py units -> text/sw3m/units.json. Found by following pointers; put back by put()"""
import glob, json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex, sw3_exe, sw3_font
from gdi import Gdi
ROOT = ex.ROOT
MG = 'BJ ERK GRI HAN KOK KT POK ROB RU SLOT'.split()
FILES = {**{'MINIGAME/MG%s.BIN' % m: 0x8c6886c0 if m == 'KT' else 0x8c6386c0 for m in MG}, 'ADVDATA/APPEND/APPEND.BIN': 0x8c6386c0, 'ADVDATA/EYECATCH/EYECATCH.BIN': 0x8c6386c0, 'SLG/GKK/KKNUCKLE.BIN': 0x8cb5b6c0}
OK = re.compile(r'[\n -~　-〿ぁ-んァ-ヶー一-龠！-～…‘’“”・☆★♪○◎●×△□■▲▼▽→←↑↓〓∀∈∋⊆￠￡‰∩∪§Α-ωА-я]+')
DATA = {'MGBJ:3d498', 'MGKT:291d0', 'MGRU:347c8', 'EYECATCH:10cf8'}         # program data that looks like text
DEV = re.compile(r'^[A-Za-z_\[]+ ?: |エラー|メモリ不足|失敗|不正|ワーク|スクリプト|モジュール|無効|範囲外|みつかりません|てすてす|せっかくだから|メッセージ(テキスト|総合|表示)|選択$|\.$')


def texts(d, base):
    """{address: (bytes, [offsets of the pointers])}"""
    out = {}
    for o in range(0, len(d) - 3, 4):
        a = struct.unpack_from('<I', d, o)[0] - base
        if not 0 <= a < len(d) or a and d[a - 1] != 0: continue
        e = d.find(b'\0', a)
        if a not in out:
            try: s = d[a:e].decode('cp932')
            except UnicodeDecodeError: continue
            if not OK.fullmatch(s) or not re.search('[ぁ-んァ-ヶ一-龠].*[ぁ-んァ-ヶ一-龠ー！？]', s.replace('\n', '')): continue
            out[a] = d[a:e], []
        out[a][1].append(o)
    return out


def name(f): return f.split('/')[-1][:-4]


def put(d, f, E):
    """d = bytearray of overlay f; the English takes the room of the Japanese, pointers follow"""
    T = {}
    for a, (b, P) in texts(bytes(d), FILES[f]).items():
        t = E.get('%s:%x' % (name(f), a))
        if t: T[a + FILES[f]] = sw3_exe.short(t.replace('|', '\n'), sw3_font.sjis) + b'\0', P
    return sw3_exe.pack(d, FILES[f], T) if T else 0


def units():
    U, first = [], {}
    g = Gdi(ex.disc('s3d1'))
    for f, base in FILES.items():
        for a, (b, _) in sorted(texts(g.read(f), base).items()):
            s = b.decode('cp932')
            if DEV.search(s) or '%s:%x' % (name(f), a) in DATA: continue
            s = s.replace('//', '|').replace('\n', '|'); u = {'id': '%s:%x' % (name(f), a), 'spk': '', 'jp': s, 'form': 'dlg'}
            if s in first: u['same'] = first[s]
            first.setdefault(s, u['id']); U.append(u)
    return U


if __name__ == '__main__':
    U = units(); os.makedirs(ROOT + '/text/sw3m', exist_ok=True); json.dump(U, open(ROOT + '/text/sw3m/units.json', 'w'), ensure_ascii=False, indent=0)
    N = [u for u in U if 'same' not in u]; print(len(U), 'texts,', len(N), 'different,', sum(len(u['jp']) for u in N), 'characters')
