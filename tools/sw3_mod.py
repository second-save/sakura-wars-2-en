"""Texts of the overlays of Sakura 3 and 4 (minigames, viewer, eyecatch, Koubu Knuckle, tile game, map): sw3_mod.py units [sw4] -> text/sw3m/units.json or sw4m. Found by following pointers; put back by put()"""
import glob, json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex, sw3_exe, sw3_font
from gdi import Gdi
ROOT = ex.ROOT
MG = 'BJ ERK GRI HAN KOK KT POK ROB RU SLOT'.split()
FILES = {**{'MINIGAME/MG%s.BIN' % m: 0x8c6886c0 if m == 'KT' else 0x8c6386c0 for m in MG}, 'ADVDATA/APPEND/APPEND.BIN': 0x8c6386c0, 'ADVDATA/EYECATCH/EYECATCH.BIN': 0x8c6386c0, 'SLG/GKK/KKNUCKLE.BIN': 0x8cb5b6c0,
         'MINIGAME/MGJT.BIN': 0x8c6386c0, 'ADVDATA/MOVE.BIN': 0x8c9f86c0}      # Sakura 4 (APPEND and EYECATCH are in both)
OK = re.compile(r'[\n -~　-〿ぁ-んァ-ヶー一-龠！-～…‘’“”・･∵∂☆★♪○◎●×△□■▲▼▽→←↑↓〓∀∈∋⊆￠￡‰∩∪§Α-ωА-я]+')
DATA = {'MGBJ:3d498', 'MGKT:291d0', 'MGRU:347c8', 'EYECATCH:10cf8', 'MGJT:38640', 'MGJT:38688'}         # program data that looks like text
DEV = re.compile(r'^[A-Za-z_\[]+ ?: |エラー|メモリ不足|失敗|不正|ワーク|スクリプト|モジュール|無効|範囲外|みつかりません|てすてす|せっかくだから|メッセージ(テキスト|総合|表示)|\.$')


FIXED = {'sw3': {'MGBJ': {0x3c23b: 'You beat Mell!', 0x3c24e: 'Mell beat you...', 0x3c261: 'A draw with Mell...', 0x3c278: 'Results', 0x3c281: 'Order'}, 'MGPOK': {0x375ab: 'Results'},
         'MGRU': {0x345d3: 'Special Rules', 0x345e8: ' Rate 1-100', 0x34600: 'Cie'}, 'MGSLOT': {0x28f8b: 'Board Game', 0x28f98: '@fm13,0 @fm26,0Closed', 0x28fb3: 'Machine closed'},
         'APPEND': {0x27ccf: 'Not available yet.', 0x28474: 'Not available yet.'},
         'EYECATCH': {0x11787: '@x@li0,0@c0@fs16,21@fi0,0@lm0,22Atk @fs14,21', 0x117c0: ' @fs16,21Def @fs14,21', 0x117e3: '\n@fs16,21Mov @fs14,21', 0x11805: ' @fs16,21Def @fs14,21'}},
         'sw4': {'EYECATCH': {0xf845: '   Overall Ability'}, 'MGJT': {0x366a8: '    ???', 0x3765b: 'To Capital set', 0x3766e: 'To Paris set', 0x37681: "Don't reset", 0x3773e: ' ', 0x37c33: 'Quit a winner?'}}}      # no pointer of their own: replaced in place

SPARE = {'MOVE': [(0x188d9, 0x189ad)]}          # error messages for the developers: room for the English


def texts(d, base):
    """{address: (bytes, [offsets of the pointers])}"""
    out = {}
    for o in range(0, len(d) - 3, 4):
        a = struct.unpack_from('<I', d, o)[0] - base
        if not 0 <= a < len(d) or a and d[a - 1] != 0 and a % 4: continue
        e = d.find(b'\0', a)
        if a not in out:
            try: s = d[a:e].decode('cp932')
            except UnicodeDecodeError: continue
            if not OK.fullmatch(s) or not re.search('[ぁ-んァ-ヶ一-龠].*[ぁ-んァ-ヶ一-龠ー！？]', s.replace('\n', '')): continue
            out[a] = d[a:e], []
        out[a][1].append(o)
    return out


def name(f): return f.split('/')[-1][:-4]


def put(d, f, E, g):
    """d = bytearray of overlay f; the English takes the room of the Japanese, pointers follow"""
    T = {}
    for a, (b, P) in texts(bytes(d), FILES[f]).items():
        t = E.get('%s:%x' % (name(f), a))
        if t: T[a + FILES[f]] = sw3_exe.short(t.replace('|', '\n'), sw3_font.sjis) + b'\0', P
    if T:
        old = bytes(d)
        try: sw3_exe.pack(d, FILES[f], T)
        except (AssertionError, StopIteration): d[:] = old; sw3_exe.pack(d, FILES[f], {a: (b.replace(b'\x81\x40', b'`') if re.search(b'[a-z]', b) else b, P) for a, (b, P) in T.items()}, 0, [(a + FILES[f], e + FILES[f]) for a, e in SPARE.get(name(f), ())])          # no room: blanks of one byte
    if name(f) == 'MGJT':          # name on the score plate: "last file name + 51"; the four bytes of the Japanese name are too few
        new = d.index(b'\0Ogami\0') + 1 + FILES[f]
        for lit, add in (0x29db8, 0x29c70), (0x32b78, 0x32af2):
            old = struct.unpack_from('<I', d, lit)[0] - FILES[f] + 51; assert d[old:old + 5] == '大神'.encode('cp932') + b'\0' and d[add] == 51 and d[add + 1] >> 4 == 7
            struct.pack_into('<I', d, lit, new); d[add:add + 2] = b'\x09\0'
    for a, t in FIXED[g].get(name(f), {}).items():
        b = sw3_exe.short(t, sw3_font.sjis).replace(b'\x81\x40', b'`'); e = d.index(b'\0', a)
        while (e + 1) % 4 and not d[e + 1]: e += 1          # filling up to the next word
        assert len(b) <= e - a, t
        d[a:e] = b.ljust(e - a, b'\0')


def units(disc='s3d1'):
    U, first = [], {}
    g = Gdi(ex.disc(disc))
    for f, base in FILES.items():
        if f not in g.files: continue
        for a, (b, _) in sorted(texts(g.read(f), base).items()):
            s = b.decode('cp932')
            if DEV.search(s) or '%s:%x' % (name(f), a) in DATA: continue
            s = s.replace('//', '|').replace('\n', '|'); u = {'id': '%s:%x' % (name(f), a), 'spk': '', 'jp': s, 'form': 'dlg'}
            if s in first: u['same'] = first[s]
            first.setdefault(s, u['id']); U.append(u)
    return U


if __name__ == '__main__':
    g = 'sw4m' if 'sw4' in sys.argv else 'sw3m'; U = units('s4' if g == 'sw4m' else 's3d1'); os.makedirs(ROOT + '/text/' + g, exist_ok=True); json.dump(U, open('%s/text/%s/units.json' % (ROOT, g), 'w'), ensure_ascii=False, indent=0)
    N = [u for u in U if 'same' not in u]; print(len(U), 'texts,', len(N), 'different,', sum(len(u['jp']) for u in N), 'characters')
