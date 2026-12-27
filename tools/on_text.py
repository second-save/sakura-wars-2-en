"""Online Teito / Online Paris: finds every text. Programs: strings reached by pointers; *.HOB windows: text chunks (type 8) = entries (length, text padded to 4, 8 zero bytes).
on_text.py -> text/on/units.json (one unit per different text, both discs together)"""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex
from gdi import Gdi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODS = 'BROMIDESWAP DAIFUGO EVENTCHAT HANAFUDA MAHJONG POKER MYROOM NET_MAP2 TITLE_MAIN PCMDATA 1ST_READ'.split()
BASES = {'1ST_READ': 0x8c010000, 'PCMDATA': 0x8c830000}; BASE = 0x8c6a0000
JP = re.compile('[ぁ-んァ-ヶ一-龥ー０-９Ａ-Ｚａ-ｚ]'); FILTER = 0x177400, 0x179600           # 1ST_READ: insults the chat refuses


def program(d, f):
    """{address of string: (text, [addresses of its pointers])}"""
    base = BASES.get(f, BASE); P, S = {}, {}
    for i in range(0, len(d) - 3, 4):
        v = struct.unpack_from('<I', d, i)[0] - base
        if 0 < v < len(d): P.setdefault(v, []).append(i)
    for a, p in P.items():
        if d[a - 1] or f == '1ST_READ' and FILTER[0] <= a < FILTER[1]: continue
        s = d[a:d.index(b'\0', a)] if 0 in d[a:a + 4000] else b''
        try: t = s.decode('cp932')
        except UnicodeDecodeError: continue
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


if __name__ == '__main__':
    U = {}
    for k in 'ont', 'onp':
        for f, a, t in every(k):
            if t not in U: U[t] = dict(id=('%s:%s' if k == 'ont' else '%s:p%s') % (f, a), spk='', form='hob' if '.' in a else 'mod', jp=t)
    os.makedirs(ROOT + '/text/on', exist_ok=True); json.dump(list(U.values()), open(ROOT + '/text/on/units.json', 'w'), ensure_ascii=False, indent=0)
    import collections; C = collections.Counter(u['id'].split(':')[0] for u in U.values()); print(len(U), sum(len(t) for t in U), dict(C))
