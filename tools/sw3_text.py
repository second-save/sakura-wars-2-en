"""Text of Sakura 3 and 4: sw3_text.py units [sw4] -> text/GAME/units.json (every Japanese string of the scripts, in the order the script uses them; 'same' = the id whose English is reused)"""
import glob, json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sw3_db
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WHO = {1: 'Ogami', 2: 'Erica', 3: 'Glycine', 4: 'Coquelicot', 5: 'Lobelia', 6: 'Hanabi', 7: 'Grand Mere', 8: 'Mell', 9: 'Cie', 10: 'Sakomizu', 11: 'Jean', 12: 'Calmare', 13: 'Ciseaux', 14: 'Cartella',
       15: 'Python', 16: 'Riche', 17: 'Leon', 18: 'Corbeau', 19: 'Nadel', 20: 'Salut', 21: 'Evian', 22: 'Ringmaster', 23: 'Laurence', 24: 'Tarebou', 25: 'Philippe', 26: 'Renault', 27: 'Napoleon', 28: 'Daniel',
       31: 'Catherine', 32: 'Paul', 34: 'Dominique', 42: 'mechanic', 57: 'Lucrezia', 64: 'Sakura', 65: 'Sumire', 66: 'Maria', 67: 'Kanna', 68: 'Iris', 69: 'Kohran', 70: 'Orihime', 71: 'Leni'}
WHO4 = {74: 'Sakura', 75: 'Sumire', 76: 'Maria', 77: 'Kanna', 78: 'Iris', 79: 'Kohran', 80: 'Orihime', 81: 'Leni', 82: 'Kayama', 83: 'Yoneda', 84: 'Kaede', 85: 'Kasumi', 86: 'Yuri', 87: 'Tsubaki', 88: 'Kotone', 89: 'Rose Group',
        90: 'Tsubomi', 91: 'Nagayasu', 92: 'Franz (dog)', 96: 'fan'}
JP = re.compile('[ぁ-んァ-ヶ一-龠０-９！？…]')


STAFF = 0x2603, 0x2502                          # commands of the staff roll: translated in text/sw3/en/staff.tsv (batch 'staff')


def form(op, t):
    """dlg = 3 lines; label = one line (answers, commands), short ones get little more room than the Japanese"""
    n = len(re.sub(r'@c\d+', '', t))
    return {'form': 'dlg'} if op == 0x1200 or '//' in t else {'form': 'label', 'px': 420 if n > 7 or op == 0x17 else max(150, n * 38)}


def files(g='sw3'):
    """{name: path}: scripts of the discs of a game, each once (asserts that copies are the same)"""
    out = {}
    for p in sorted(glob.glob('%s/work/s%sd?/**/*.SB[XN]' % (ROOT, g[2]), recursive=True)):
        n = os.path.basename(p)
        if n in out: n = p.split('work/s%sd' % g[2])[1].replace('/', '_') if open(out[n], 'rb').read() != open(p, 'rb').read() else None
        if n: out[n] = p
    return out


def strings(raw):
    """[(index, speaker, command, text)] in script order, unused ones at the end"""
    d, S = sw3_db.load(raw)
    if not S: return []
    at, n, _, fn = struct.unpack_from('<4I', d, 4); w = struct.unpack_from('<%dH' % (at // 2), d); st = (24 + 16 * fn) // 2; who, seen, out = '', set(), []
    J = {i: t for i, t in enumerate(s.decode('cp932') for s in S) if JP.search(t) and t[0] != '◆'}
    i, c = st, []                       # c = (pushed number or None, word) of the command being read
    while i < len(w):
        x = w[i]; i += 1
        if x == 0x10: c.append((w[i] | w[i + 1] << 16, x)); i += 2; continue
        if x != 1: c.append((x & 0x7fff if x >> 15 else None, x)); continue
        op = c[-1][1] if c else 0
        if op == 0x1000 and len(c) >= 5 and c[-5][0] is not None: who = c[-5][0]
        for j, (k, _) in enumerate(c):
            # small numbers are strings only as the text of a message
            if k in J and k not in seen and (k > 40 or j == len(c) - (3 if op == 0x1200 else 4 if op == 0x430c else 2 if op == 0x440a else 0)): seen.add(k); out.append((k, WHO.get(who, '#%s' % who if who != '' else '') if op == 0x1200 else '', op, J[k]))
        c = []
    return out + [(k, '', 0, t) for k, t in J.items() if k not in seen]


if __name__ == '__main__':
    g = sys.argv[2] if len(sys.argv) > 2 else 'sw3'; first, U = {}, []
    if g == 'sw4': WHO.update(WHO4)
    for f, p in files(g).items():
        for k, who, op, t in strings(open(p, 'rb').read()):
            if g == 'sw4' and f.startswith('EV') and len(t) == 1: continue        # films played with voice and no box: only the first character of the line was kept
            u = {'id': '%s:%d' % (f.replace('.SBX', '').replace('.SBN', ''), k), 'spk': who, 'op': op, 'jp': t, **form(op, t)}
            if op in STAFF: u['staff'] = 1
            if f.startswith('S1106') and 'px' in u: u['px'] = 420       # letters and staff roll: the whole screen is free
            if (who, t) in first and first[who, t][1] == u['form']: u['same'] = first[who, t][0]
            else: first[who, t] = u['id'], u['form']
            U.append(u)
    assert len({u['id'] for u in U}) == len(U)
    os.makedirs(ROOT + '/text/' + g, exist_ok=True); json.dump(U, open('%s/text/%s/units.json' % (ROOT, g), 'w'), ensure_ascii=False, indent=0)
    N = [u for u in U if 'same' not in u]; print(len(U), 'strings,', len(N), 'different,', sum(len(u['jp']) for u in N), 'characters; same text whoever speaks:', len({u['jp'] for u in N}), sum(map(len, {u['jp'] for u in N})))
