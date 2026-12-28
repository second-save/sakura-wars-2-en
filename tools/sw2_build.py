"""Build the English Sakura 2 discs: sw2_build.py [--draft] [DISC..] (s2d1 s2d2 s2d3) -> build/sw2/DISC/disc.gdi.   --draft: lines without English show their number"""
import glob, hashlib, multiprocessing, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batches, s8c, sw2_battle, sw2_calls, sw2_cards, sw2_db, sw2_exe, sw2_extra, sw2_gfx, sw2_lcd, sw2_movie, sw2_pages, sw2_pal, sw2_screens, sw2_sim, sw2_sizes, sw2_staff, sw2_text as T
from disc import Disc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRAFT = '--draft' in sys.argv
batches.GAME = 'sw2'
CTL = {'s': 0xfffc, 'w': 0xfffb, 'page': 0xfffa}
WIN_PX, WIN_CODE = 504, {'{n}': 2, '{p}': 3, '{s}': 4}      # system windows: text width; codes of sw2_exe.MSG

# minigame archives: members with words
GAMES = {'MGMRSPR.ALL': (0, 0x3800, 0x12000), 'MGKR_DAT.ALL': (0x63000,), 'MGOH_DAT.ALL': (0x35000,), 'MGRNDATA.ALL': (0, 0x5800, 0x12000), 'IRIS_DAT02.ALL': (0x60000,), 'SUMI_DAT02.ALL': (0x5a000,)}

DATA = None         # what english() returned, the same in every process


def start(d):
    global DATA
    DATA = d


def english():
    """{(Japanese, speaker): list of units}, {id: ..} of the missing ones, letter pairs"""
    P = T.Pairs(); E = {r[0]: r[1] for p in sorted(glob.glob(ROOT + '/text/sw2/en/*.tsv')) for r in batches.rows(p) if len(r) == 2}
    out, miss = {}, []
    for u in batches.units('sw2'):
        i = u.get('same', u['id'])
        if i not in E:
            miss.append(i)
        out[u['jp'], u['spk']] = lay(P, u['form'], E.get(i, '[%s]' % i))
    win = windows(P); digits = [P.units(c)[0] for c in '0123456789ABCD']
    sw2_cards.tutorial(sw2_cards.raw('CARD_HI.ALL')[sw2_cards.TEXT:], P.units)       # its letter pairs belong in the font too
    assert DRAFT or not miss, '%d lines have no English: %s' % (len(miss), miss[:5])
    print(len(P.code), 'letter pairs,', len(miss), 'lines without English')
    return out, P, win, digits


def lay(P, form, t):
    out = []
    parts = batches.pages(t)
    for body, tag in parts:
        w = body.strip() if len(parts) > 1 else body         # a blank at the edge joins the text to a name the game adds
        L = w.split('|') if form == 'choice' else batches.wrap(w, *batches.LIM['sw2']['dlg']) or w.split('|')
        for n, l in enumerate(L):
            out += [T.NL] * (n > 0)
            for a in re.split(r'(\{\w+\})', l):
                m = re.fullmatch(r'\{([a-z]+)(\d+)\}', a)
                out += [CTL[m[1]], int(m[2])] if m else P.units(a)
        if tag:
            n = re.sub(r'\D', '', tag); out += [0xfffa, int(n)] if n else [0xfffd]
    return out


def windows(P):
    """system messages: (columns, rows, codes), text wrapped to the window, the window fitted to the text"""
    R = {int(a): b for a, b in batches.rows(ROOT + '/text/sw2/windows.tsv')}; out = []
    nat = lambda s: sum(advance(p) for p in T.split(s))
    fill = lambda s: s.replace('{n}', '000').replace('{p}', 'D').replace('{s}', '0')
    for i in range(116):
        t = R[i] if R[i][0] != '=' else R[int(R[i][1:])]; L = []
        for part in t.split('\\n'):
            cur = ''
            for w in part.split(' '):
                if cur and nat(fill(cur + ' ' + w)) > WIN_PX:
                    L.append(cur); cur = w
                else:
                    cur = cur + ' ' + w if cur else w
            L.append(cur)
        u = []
        for n, l in enumerate(L):
            u += [1] * (n > 0)
            for a in re.split(r'(\{\w\})', l):
                u += [WIN_CODE[a]] if a in WIN_CODE else P.units(a)
        assert len(L) <= 10, i
        out.append((max(8, -(-(max(nat(fill(l)) for l in L) + 8) // 32)), len(L), u))
    return out


def advance(p):
    """letters in the system windows keep their full width"""
    return min(32, sum(T.W[c] for c in p))


def font(raw, P):
    d = bytearray(P.paint(s8c.unpack(raw))); o = sw2_exe.ADV_W - sw2_exe.FONT
    for p, (code, _) in P.code.items():
        d[o + code - 0x8140] = advance(p)
    return s8c.pack(sw2_extra.font(bytes(d), P), raw)


def script(raw):
    E, d = DATA[0], s8c.unpack(raw)
    H, L = T.parse(d); R = {i: E.get((s, spk)) for i, s, spk, form in sw2_db.adv(d) if sw2_db.translatable(s)}
    return T.build(d, [R.get(i) or u for i, u in enumerate(L, 1)], raw) if any(R.values()) else raw


def mes(d):
    """battle messages, end to end like the originals; one starting with a full-width zero is switched off (the game ends the talk there), so it stays"""
    r = sw2_db.mes(d)
    if not r:
        return d
    E = DATA[0]; o = bytearray(4 + 4 * len(r)); struct.pack_into('>I', o, 0, len(r)); at = {}
    for i, off, h, u in r:
        s = sw2_db.text(u); u = E[s, sw2_db.SPK.get(h[0] >> 2, 'other%d' % (h[0] >> 2))] if sw2_db.translatable(s) and u[0] != 0x824f else u
        struct.pack_into('>I', o, 4 + 4 * i, len(o)); o += h + struct.pack('<%dH' % (len(u) + 1), *u, 0xffff)
    lip = 0x3800 if len(d) > 0x3800 else len(d)
    assert len(o) <= lip, 'battle messages too long'
    return bytes(o) + d[len(o):lip] + d[lip:]


def movie(name, d):
    """English movie; encoded once per change of its subtitles or the tools"""
    num = int(name[-6:-4]); L = sw2_movie.subs(num)
    if not L: return d
    src = b''.join(open('%s/tools/%s.py' % (ROOT, t), 'rb').read() for t in ('sfd', 'sw2_movie')); os.makedirs(ROOT + '/build/cache2', exist_ok=True)
    c = '%s/build/cache2/%02d-%s.sfd' % (ROOT, num, hashlib.sha1(src + repr((L, sw2_movie.CARDS.get(num))).encode() + d).hexdigest())
    if not os.path.exists(c):
        for old in glob.glob('%s/build/cache2/%02d-*' % (ROOT, num)): os.remove(old)
        t = '%s.%d' % (c, os.getpid()); open(t + '.in', 'wb').write(d); sw2_movie.sfd.patch(t + '.in', t, sw2_movie.Edit(num, t + '.in')); os.remove(t + '.in'); os.replace(t, c)
    return open(c, 'rb').read()


def job(a):
    kind, name, raw = a
    if kind == 'adv':
        return script(raw)
    if kind == 'mes':
        return mes(raw)
    if kind == 'extra': return sw2_extra.program(raw, DATA[1])
    if kind == 'low':
        return s8c.pack(mes(s8c.unpack(raw)), raw)
    if kind == 'pal':
        return s8c.pack(sw2_pal.patch(name, s8c.unpack(raw)), raw) if s8c.head(raw) else sw2_pal.patch(name, raw)
    if kind == 'screen':
        return sw2_screens.patch(name, raw)
    if kind == 'pic':
        z = s8c.head(raw); u, e = s8c.unpack(raw, True) if z else (raw, 0); d, n = sw2_gfx.patch(u)
        if not n: return raw
        d = sw2_calls.patch(os.path.basename(name), d)
        if not z: return d
        p = s8c.pack(d, raw)
        if not any(raw[e:]): return p
        assert len(p) <= e, (name, 'would run into the data behind it')     # MGKNDATA: more members at fixed offsets
        return p.ljust(e, b'\0') + raw[e:]
    if kind == 'vdp1':
        raw, col = raw; b = os.path.basename(name)[:3]; u = s8c.unpack(raw); d = sw2_battle.vdp1(u) or u
        d = sw2_sim.vdp1(d) if b == 'M92' else sw2_sim.directory(b, d, col) if b in sw2_sim.DIRECTORY else d
        return s8c.pack(d, raw) if d is not u else raw
    if kind == 'vdp2': return sw2_sim.vdp2(os.path.basename(name)[:3], raw)
    if kind == 'page': return s8c.pack(sw2_pages.patch(name, s8c.unpack(raw)), raw)
    if kind == 'movie': return movie(name, raw)
    if kind == 'info':
        o, t = sw2_screens.archive(raw, sw2_battle.info(raw)); return o, t
    if kind == 'lcd': return sw2_lcd.patch(raw)
    if kind == 'staff': return sw2_screens.archive(*sw2_staff.roll(raw))
    if kind == 'names': return sw2_screens.archive(raw, {**sw2_staff.cards(), **sw2_staff.last(raw)})
    if kind == 'cards':
        t = sw2_cards.TEXT; new = sw2_cards.tutorial(raw[t:], DATA[1].units); assert len(new) < 0x20000
        o, T = sw2_screens.archive(raw[:t], {**sw2_cards.members(raw, sw2_cards.raw()), 0x17e000: sw2_screens.member('CARD_HI', 0x17e000, s8c.unpack(raw[0x17e000:]))})
        a = len(o) + 2047 & ~2047; T[struct.pack('<2I', t >> 11, 0x2938)] = struct.pack('<2I', a >> 11, len(new) + 3 & ~3); return (o.ljust(a, b'\0') + new).ljust(a + len(new) + 2047 & ~2047, b'\0'), T
    if kind == 'game':
        N = {}
        for o in GAMES[os.path.basename(name)]:
            d, n = sw2_gfx.patch(s8c.unpack(raw[o:])); assert n, (name, o); N[o] = d
        return sw2_screens.archive(raw, N)
    return font(raw, DATA[1])


def build(key, pool):
    D = Disc(key, '%s/build/sw2/%s' % (ROOT, key)); jobs, table, size = [], {}, {}
    for f in D.g.files:
        b = os.path.basename(f)
        if re.fullmatch(r'SK\d{4}\w*\.CMP', b) and b[:6] not in sw2_db.SKIP: jobs.append(('adv', f, D.read(f)))
        elif re.fullmatch(r'(SYS\d+|STNSYS\d+|EV\d+)\.MES', b): jobs.append(('mes', f, D.read(f)))
        elif re.fullmatch(r'M(5[1-4]|92)LOW\.CMP', b): jobs.append(('low', f, D.read(f)))      # exercise battles: messages at the start of the packed file
        elif sw2_pal.wanted(f): jobs.append(('pal', f, D.read(f)))
        elif re.fullmatch(r'GOVER[KT]V1\.CMP|PBOOK_FL91A\.CMP', b): jobs.append(('page', f, D.read(f)))
        elif re.fullmatch(r'(PBOOK_|SINRAI|M_NAME|T_MARK|CMD_WIN|LIPS_[NT]|SAKUSENW|MINIGAME|INST_|MGSKDATA|MGKNDATA)\w*\.(CMP|CG|BIN)', b): jobs.append(('pic', f, D.read(f)))
        elif re.fullmatch(r'M\d\dVDP1\.CMP', b): jobs.append(('vdp1', f, (D.read(f), D.read(f[:-8] + 'COL.BIN') if b[:3] in sw2_sim.DIRECTORY else None)))
        elif re.fullmatch(r'M9[123]VDP2\.CMP', b): jobs.append(('vdp2', f, D.read(f)))
        elif re.fullmatch(r'SK2MV_\d\d\.SFD', b): jobs.append(('movie', f, D.read(f)))
        elif b == 'INFONAME.BIN': jobs.append(('info', f, D.read(f)))
        elif b == 'LCD.ALL': jobs.append(('lcd', f, D.read(f)))
        elif b == 'EDSTF.ALL': jobs.append(('staff', f, D.read(f)))
        elif b == 'EDDATA.ALL': jobs.append(('names', f, D.read(f)))
        elif b in GAMES: jobs.append(('game', f, D.read(f)))
        elif b == 'CARD_HI.ALL': jobs.append(('cards', f, D.read(f)))
        elif re.match(r'LOAD(DK)?\d', b) or b.split('.')[0] in sw2_screens.names(): jobs.append(('screen', f, D.read(f)))
        elif b == 'OMKMODE.BIN': jobs.append(('extra', f, D.read(f)))
        elif b == 'FNT4B.CMP': jobs.append(('font', f, D.read(f)))
    for (k, f, d), o in zip(jobs, pool.imap(job, jobs, 1)):
        if k == 'vdp1': d = d[0]
        if k == 'info': o, info = o
        elif k in ('screen', 'game', 'staff', 'names', 'cards'): o, t = o; table.update(t)
        if o != d:
            D.replace(f, o)
            if k not in ('adv', 'mes', 'movie') and not f.endswith('.ALL') and len(o) != len(d): size[os.path.basename(f).split('.')[0]] = len(d), len(o)
    win, digits = DATA[2:]
    D.replace('1_SK2.BIN', sw2_exe.boot(D.read('1_SK2.BIN')))
    S = {f: D.read(f) for f in D.g.files if re.search(r'SAKURA3/0000\w+\.BIN$', f)}; S['SAKURA1/SK2_ADV.BIN'] = sw2_exe.windows(sw2_exe.adv(D.read('SAKURA1/SK2_ADV.BIN')), win, digits)
    S['SAKURA3/0000DAIF.BIN'] = sw2_exe.cards(S['SAKURA3/0000DAIF.BIN'])
    for old, new in table.items():      # where the archives' members are now
        L = [f for f in S if old in S[f]]; assert len(L) == 1 and S[L[0]].count(old) == 1, (old.hex(), L); S[L[0]] = S[L[0]].replace(old, new)
    S['SAKURA2/SLGNTSV.BIN'] = sw2_exe.windows(D.read('SAKURA2/SLGNTSV.BIN'), win, digits)
    for f in D.g.files:
        if re.search(r'SAKURA[12]/(TITLE_D|SINMODE|SK2_SLG)\.BIN$', f): S[f] = D.read(f)
    known = {}
    for f in S:                         # packed sizes in the code
        for b, (old, new) in size.items():
            if old != new: S[f], n = sw2_sizes.fix(S[f], b, old, new); known[b] = known.get(b, 0) + n
    print('sizes in programs:', {b: n for b, n in known.items() if n or b.startswith('PBOOK')})
    for f, d in S.items(): D.replace(f, d)
    for f in D.g.files:
        if re.search(r'/(M(?!90)\d\dDC|SLGGOVER)\.BIN$', f):
            b = sw2_exe.battle(D.read(f))
            for old, new in info.items(): assert b.count(old) == 1, (f, old.hex()); b = b.replace(old, new)
            D.replace(f, b)
    print(key, len(jobs), 'text and picture files, moved:', len(D.moved))


if __name__ == '__main__':
    start(english())
    with multiprocessing.Pool(6, start, (DATA,)) as pool:
        for key in [a for a in sys.argv[1:] if a[0] != '-'] or ['s2d1', 's2d2', 's2d3']:
            build(key, pool)
