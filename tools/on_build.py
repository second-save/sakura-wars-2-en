"""English Sakura Wars Online: on_build.py ont|onp -> build/on/KEY/disc.gdi. Texts text/on/en/*.tsv + tables.tsv, pictures tools/on_art_*.py.  on_build.py KEY dry: texts only, nothing written"""
import glob, importlib, json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batches, disc, ex
import on_text as O
from gdi import Gdi
ROOT = O.ROOT; NL = '%%%%'; EXTRA = set()


def english():
    """{Japanese: (English, columns)} and for the voices {(character, Japanese): English}"""
    E = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for p in glob.glob(ROOT + '/text/on/en/*.tsv') for l in open(p, encoding='utf8') if '\t' in l}
    M, V, miss = {}, {}, 0
    for u in json.load(open(ROOT + '/text/on/units.json')):
        e = E.get(u['id']); miss += e is None
        if e in (None, 'NOT TEXT', '-') or u['id'] == 'EVENTCHAT:040c34': continue         # that one is no text
        a = u['id'].split(':')
        if a[0] == 'EVENTCHAT' and 0x3595c <= int(a[1].lstrip('p').split('.')[0], 16) < 0x36a00: e = e.rstrip() + ' '          # when, where and who of the party game: the program joins them
        if u['form'] == 'voice': V[O.WHO.index(u['spk']), u['jp']] = padded([x for p in e.split('|') for x in batches.fold(p, 12)], 12)
        else: M[u['jp']] = coded(u['jp'], e), u['cols']
    for l in open(ROOT + '/text/on/extra.tsv', encoding='utf8'):
        j, e = l.rstrip('\n').split('\t'); EXTRA.add(j)
        if e != '=': M[j] = e, 99
        assert j in M, j
    print(len(M), 'texts,', len(V), 'voice lines, without English:', miss)
    return M, V


CODES = re.compile(r'^(?:[\ue000-\uf8ff]+(?:\d{4})?)+')          # colour and icon codes, which the translators don't see


def coded(j, e):
    """English text with the codes in front of and behind the Japanese one"""
    if re.match('[\ue049\ue091]', j): return j[:3] + '0007' + e.strip(' 0123456789') + j[-12:]         # title between two icons (TETYOU)
    if '\ue468' in j[1:-1]: e = e.replace('|', '\ue468')
    q = re.match('^[\u3000 ]{2,}(?=[^\u3000 ])', j)
    if q and '|' not in e and '\n' not in j:         # centred with blanks
        a = O.cells(q[0]); n = O.cells(j) - O.cells(j.rstrip('\u3000 ')); w = O.cells(j) - n + max(a, n); e = e.strip(); return ' ' * max(0, w - len(e) >> 1) + e + ' ' * (n and max(0, w - len(e) - (w - len(e) >> 1)))
    m = CODES.match(j); z = re.search('[\ue000-\uf8ff]+$', j)
    if m and not e.startswith(m[0]):
        n = re.search(r'\d{4}$', m[0]); e = m[0] + (e[4:] if n and e.startswith(n[0]) else e)
    return e + z[0] if z and not e.endswith(z[0]) else e


def padded(L, c): return ''.join(x.ljust(c) for x in L[:-1]) + L[-1]


def moved(b, base, L, extra=()):
    """L: [(pointer places, old place, old length, new text)]: writes the texts into the freed places and turns the pointers"""
    room = []; end = {}
    for p, x, n, e in L:
        q = x + (n + 4 & ~3)
        while any(b[x + n:q]): q -= 1
        end[x] = q
    for x, q in sorted(end.items()):
        if room and room[-1][1] >= x: room[-1][1] = max(q, room[-1][1])
        else: room.append([x, q])
    for x, q in room: b[x:q] = bytes(q - x)
    room += [list(r) for r in extra]; at = {}
    for t in sorted({e for *_, e in L}, key=lambda t: (-len(t), t)):
        r = min((r for r in room if r[1] - r[0] > len(t)), key=lambda r: r[1] - r[0], default=None)
        if r is None: raise ValueError('no room for %r (%d bytes too much)' % (t, sum(len(x) + 4 & ~3 for x in {e for *_, e in L}) - sum(q - x for x, q in end.items())))
        at[t] = r[0]; b[r[0]:r[0] + len(t)] = t; r[0] += len(t) + 4 & ~3
    for p, x, n, e in L:
        for q in p: struct.pack_into('<I', b, q, base + at[e])
    return sum(r[1] - r[0] for r in room)


def program(d, f, M, V):
    b = bytearray(d); base = O.BASES.get(f, O.BASE); S = O.program(d, f, EXTRA); L = []; v = O.voices(d, S) if f not in O.BASES else None; mine = {}
    if v:
        for i, a in enumerate(v[1]):
            t = d[a:d.index(b'\0', a)]; e = V.get((O.role(i)[0], t.decode('cp932')))
            mine.setdefault(a, set()).add(v[0] + 12 * i)
            if e: L.append(([v[0] + 12 * i], a, len(t), e.encode('cp932')))
    for a, (t, p) in S.items():
        e = M.get(t); p = [q for q in p if q not in mine.get(a, ())]
        if not e or not p: continue
        e, c = e; J = e.split('|'); s = '\n'.join(J) if '\n' in t or len(J) == 1 else padded(J, c)
        L.append((p, a, len(t.encode('cp932')), s.encode('cp932')))
    # a place is free only when every pointer to it moves
    n = {}
    for p, x, *_ in L: n[x] = n.get(x, 0) + len(p)
    keep = {x for x in n if x in S and n[x] < len(S[x][1])}
    M2 = [t for t in L if t[1] not in keep]; left = moved(b, base, M2) if M2 else 0
    return bytes(b), len(M2), len(L) - len(M2), left


def hob(d, M):
    """window file with English texts; windows with one line grow to the longest text"""
    o, at, n, win = bytearray(), 0, 0, None
    while at < len(d):
        t, s = struct.unpack_from('<2I', d, at); c = bytearray(d[at:at + s])
        if t == 3: win = len(o)
        if t == 8:
            (_, _, L), = [x for x in O.hob(d) if x[0] == at]; rows, cols = struct.unpack_from('<2I', o, win + 16 + 23 * 4); N = []; w = cols; r = rows
            for j in L:
                e = M.get(j)
                if e:
                    k = O.PRE.match(j); k = k[0] if k else ''; J = e[0][len(k):].split('|'); n += 1; w = max(w, max(map(len, J)) if rows == 1 or NL in j else 0); r = max(r, len(J)) if NL in j else r
                    e = k + (NL.join(J) if NL in j else padded(J, cols))
                N.append((e or j).encode('cp932'))
            body = b''.join(struct.pack('<I', len(x) + 4 & ~3) + x.ljust(len(x) + 4 & ~3, b'\0') + bytes(8) for x in N)
            if N != [x.encode('cp932') for x in L]:
                size = 16 + len(body) + 31 & ~31; c = bytearray(struct.pack('<2I', 8, size) + d[at + 8:at + 16] + body.ljust(size - 16, b'\0'))
                if len(L) < 100: struct.pack_into('<2I', o, win + 16 + 23 * 4, rows, w)
        o += c; at += s
    at = 0
    while at < len(o):
        t, s = struct.unpack_from('<2I', o, at)
        if t == 14 and struct.unpack_from('<I', o, at + 12)[0] == len(d): struct.pack_into('<I', o, at + 12, len(o))
        at += s
    return bytes(o), n


if __name__ == '__main__':
    key = sys.argv[1]; dry = len(sys.argv) > 2; M, V = english(); g = Gdi(ex.disc(key)); D = None if dry else disc.Disc(key, '%s/build/on/%s' % (ROOT, key))
    ART = [importlib.import_module(os.path.basename(m)[:-3]) for m in sorted(glob.glob(ROOT + '/tools/on_art_*.py'))]
    for f in O.MODS:
        d = g.read(f + '.BIN')
        try: b, n, k, left = program(d, f, M, V); print(f, n, 'texts, kept', k, 'room left', left)
        except ValueError as x: print('!!', f, x); continue
        for m in ART:
            h = getattr(m, {'1ST_READ': 'exe_pictures', 'NET_MAP2': 'net_map2_pictures'}.get(f, '-'), None)
            if h: n = h(b); assert len(n) == len(b); b = bytes(n)
        if D and b != d: D.replace(f + '.BIN', b)
    for f in sorted(g.files):
        if f.endswith('.HOB'):
            d = g.read(f); assert hob(d, {})[0] == d, f; b, n = hob(d, M)
            if n: print(f, n, 'texts, %d -> %d bytes' % (len(d), len(b)))
            if D and n: D.replace(f, b)
    if D:
        seen = {}
        for m in ART:
            for f, d in m.pictures(g.read).items(): assert seen.setdefault(f, m) is m and not f.endswith('.BIN'), f; D.replace(f, d)
    print(key, 'done')
