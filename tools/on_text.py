"""Online Teito / Online Paris: finds every text. Programs: strings reached by pointers; *.HOB windows: text chunks (type 8) = entries (length, text padded to 4, 8 zero bytes).
on_text.py -> text/on/units.json (one unit per different text, both discs together) and text/on/batch/*.tsv
Card game and chat lines: a table of records (pointer, voice, faces; 12 bytes) in six programs: 100 situations each for koi-koi, poker, mahjong, daifugo, then 150 for the chat, for each of 29 characters: unit v:CC:RECORD per character and text."""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex
from gdi import Gdi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODS = 'BROMIDESWAP DAIFUGO EVENTCHAT HANAFUDA MAHJONG POKER MYROOM NET_MAP2 TITLE_MAIN PCMDATA 1ST_READ'.split()
BASES = {'1ST_READ': 0x8c010000, 'PCMDATA': 0x8c830000}; BASE = 0x8c6a0000
JP = re.compile('[ぁ-んァ-ヶ一-龥ー０-９Ａ-Ｚａ-ｚ]'); PRE = re.compile(r'^(?:\d[0-9A-F]{13}|\d{4}(?=[^\x00-\x7f]))')           # numbers for the program at the start of a window text
FILTER = 0x177400, 0x179600           # 1ST_READ: insults the chat refuses


def program(d, f, extra=()):
    """{address of string: (text, [addresses of its pointers])}; extra: texts taken although they look like data (text/on/extra.tsv)"""
    base = BASES.get(f, BASE); P, S = {}, {}
    for i in range(0, len(d) - 3, 4):
        v = struct.unpack_from('<I', d, i)[0] - base
        if 0 < v < len(d): P.setdefault(v, []).append(i)
    for a, p in P.items():
        if f == '1ST_READ' and FILTER[0] <= a < FILTER[1] or d[a - 1] and not extra: continue
        s = d[a:d.index(b'\0', a)] if 0 in d[a:a + 4000] else b''
        try: t = s.decode('cp932')
        except UnicodeDecodeError: continue
        if t in extra: S[a] = t, p; continue
        if d[a - 1]: continue
        j = len(JP.findall(t))
        if len(s) < 2 or len(t) == 1 and a % 4 or not j or j * 4 < len(t) or re.search('[\x01-\x08\x0b-\x1f｡-ﾟ]', t) or t.endswith('\n') or not re.search('[ぁ-んァ-ヶ一-龥]', t): continue
        S[a] = t, p
    return S


def hob(d):
    """[(chunk place, chunk size, [text, ..])] of the text chunks"""
    at, o = 0, []
    while at < len(d):
        t, s = struct.unpack_from('<2I', d, at)
        if t == 8:
            q, e, L = at + 16, at + s, []
            while q + 4 <= e:
                k, = struct.unpack_from('<I', d, q)
                if not k or q + 4 + k > e: break
                L.append(d[q + 4:q + 4 + k].rstrip(b'\0').decode('cp932')); q += 12 + k
            o.append((at, s, L))
        at += s
    return o


def every(key):
    """(file, place, text) of a disc"""
    g = Gdi(ex.disc(key))
    for f in MODS:
        for a, (t, p) in sorted(program(g.read(f + '.BIN'), f).items()): yield f, '%06x' % a, t
    for f in sorted(g.files):
        if f.endswith('.HOB'):
            for at, s, L in hob(g.read(f)):
                for i, t in enumerate(L):
                    if re.search('[ぁ-んァ-ヶ一-龥]', t): yield f[:-4], '%06x.%d' % (at, i), t


WHO = ('Sakura Sumire Maria Kanna Iris Kohran Orihime Leni Erica Glycine Coquelicot Lobelia Hanabi Ogami Kayama Tsubaki Yuri Kasumi Mell Cie Kaede Tenkai Satan Kyogoku Okubo Boy Suiko Kio Ayame').split()
GAMES = 'koikoi', 'poker', 'mahjong', 'daifugo'


def voices(d, S):
    """(offset of the table, [address of the text of every record]) of a program, or None"""
    at = sorted(p for x, (t, P) in S.items() if t == 'こいこい！' for p in P)
    for a in at:
        L = []
        while a + 12 * len(L) + 4 <= len(d):
            v = struct.unpack_from('<I', d, a + 12 * len(L))[0] - BASE
            if v not in S and not (0 < v < len(d) and len(L) < 15950 and d[v - 1] == 0): break
            L.append(v)
            if len(L) == 15950: return a, L


def role(i):
    """record number -> (character, game, situation)"""
    if i < 11600: return i // 100 % 29, GAMES[i // 2900], i % 100
    return (i - 11600) // 150, 'chat', (i - 11600) % 150


def cells(t): return sum(1 if ord(c) < 128 else 2 for c in t)


def window(d, at):
    """rows, columns of the window whose text chunk is at `at`: two numbers near the end of the chunk type 3 before it"""
    p = 0; last = None
    while p < at:
        t, s = struct.unpack_from('<2I', d, p)
        if t == 3: last = struct.unpack_from('<2I', d, p + 16 + 23 * 4)
        p += s
    return last


if __name__ == '__main__':
    import collections, glob
    U, V = {}, {}; Z = '０１２３４５６７８９'
    for k in 'ont', 'onp':
        g = Gdi(ex.disc(k)); pre = '' if k == 'ont' else 'p'
        for f in MODS:
            d = g.read(f + '.BIN'); S = program(d, f); v = voices(d, S) if f not in BASES else None; used = set()
            if v:
                for i, a in enumerate(v[1]):
                    t = d[a:d.index(b'\0', a)].decode('cp932'); c, G, n = role(i); used.add(a)
                    if t.strip('\u3000 ') and t not in V.setdefault(c, {}): V[c][t] = dict(id='v%02d:%05d' % (c, i), spk=WHO[c], form='voice', jp=t, cols=12, rows=2, at='%s %02d' % (G, n))
            for a, (t, p) in sorted(S.items()):
                if a in used or t in U: continue
                r = [m.end() for m in re.finditer('\u3000{2,}(?=[^\u3000])', t)]; cols = cells(t[:r[0]]) if r and r[0] <= 20 else 0
                U[t] = dict(id='%s:%s%06x' % (f, pre, a), spk='', form='mod', jp=t, cols=cols or max(6, cells(t.split('\n')[0].strip('\u3000 '))), rows=-(-cells(t) // cols) if cols else 1 + t.count('\n'))
        for f in sorted(g.files):
            if not f.endswith('.HOB'): continue
            d = g.read(f)
            for at, s, L in hob(d):
                rows, cols = window(d, at)
                for i, t in enumerate(L):
                    if not re.search('[ぁ-んァ-ヶ一-龥]', t) or t in U: continue
                    J = PRE.sub('', t).split('%%%%'); w = max(map(cells, J)); dia = f == 'D_WINDOW.HOB' and len(L) > 100
                    U[t] = dict(id='%s:%s%06x.%d' % (f[:-4], pre, at, i), spk='', form='hob', jp=t, cols=max(28, w) if dia else max(cols, w), rows=len(J) if dia else max(rows, len(J)))
    A = [u for c in sorted(V) for u in V[c].values()]; R = list(U.values())
    json.dump(A + R, open(ROOT + '/text/on/units.json', 'w'), ensure_ascii=False, indent=0); os.makedirs(ROOT + '/text/on/batch', exist_ok=True)
    print(len(A), sum(len(u['jp']) for u in A), {WHO[c]: len(V[c]) for c in V}); print(len(R), sum(len(u['jp']) for u in R))
    for c in V: open('%s/text/on/batch/v%02d.tsv' % (ROOT, c), 'w').write('== %s\n' % WHO[c] + ''.join('\t'.join([u['id'], u['at'], re.sub('\u3000{2,}', '/', u['jp'])]) + '\n' for u in V[c].values()))
    n, size, o = 1, 0, []
    T = [u for u in R if len(re.findall(r'(?<!\d)000\d(?=\D)', u['jp'])) > 1]; open(ROOT + '/text/on/tables.txt', 'w').write(''.join('%s\t%dx%d\t%s\n' % (u['id'], u['cols'], u['rows'], u['jp']) for u in T)); R = [u for u in R if u not in T]
    for u in R + [None]:
        if u is None or size + len(u['jp']) > 4000: open('%s/text/on/batch/m%02d.tsv' % (ROOT, n), 'w').write(''.join(o)); n += 1; size = 0; o = []
        if u: o.append('\t'.join([u['id'], '%dx%d' % (u['cols'], u['rows']), re.sub('\u3000{2,}', '/', u['jp'].replace('\n', '\\n')) if '%%%%' not in u['jp'] else u['jp'].replace('%%%%', '|')]) + '\n'); size += len(u['jp'])
    print(n - 1, 'other batches')
