"""English build of Sakura 3 and 4: sw3_build.py s3d1 [s3d2 s3d3 s4] [--marker] -> build/sw3/DISC/disc.gdi, build/sw4/s4/disc.gdi. --marker: every message shows its id instead of the text"""
import concurrent.futures, glob, hashlib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batches, disc, sw3_db, sw3_exe, sw3_font, sw3_gfx, sw3_lip, sw3_mod, sw3_movie, sw3_sys, sw3_text, sw4_ending
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def english(g='sw3'):
    """{id: English}, following 'same'"""
    E = {}
    for p in glob.glob('%s/text/%s/en/*.tsv' % (ROOT, g)):
        for r in batches.rows(p): E[r[0]] = r[1]
    batches.GAME = g
    return {u['id']: batches.lines(g, u, E[u.get('same', u['id'])]) for u in batches.units(g) if u.get('same', u['id']) in E}


def overlays(g):
    """{id: English} of the overlay texts"""
    E = {r[0]: r[1] for p in glob.glob('%s/text/%sm/en/*.tsv' % (ROOT, g)) for r in batches.rows(p)}
    return {u['id']: E[u.get('same', u['id'])] for u in batches.units(g + 'm') if u.get('same', u['id']) in E}


def voiced(g):
    """{voice: English} of the lines that have their text only in the LIP files"""
    return {int(r[0]): b'//'.join(map(sw3_font.sjis, batches.lines(g, {'id': r[0], 'form': 'dlg'}, r[1]))) for r in batches.rows('%s/text/%s/lip.tsv' % (ROOT, g)) if r[0].isdigit()}


def script(raw, name, E, marker):
    d, S = sw3_db.load(raw); n = 0; small = set()
    for k, _, op, jp in sw3_text.strings(raw):
        i = '%s:%d' % (name, k)
        t = ['%s The quick brown fox jumps over' % i.replace(':', '-'), 'the lazy dog. "Voilà, Grand Mère!"'] if marker else E.get(i)
        if t and name == 'S0410' and 2531 <= k < 2954 and not marker:             # staff roll of Sakura 4 (from 2954 on: a chronology the game never shows)
            t = [sw4_ending.roll(t[0])]; small |= {k} if t[0][1] else set(); t = [t[0][0]]
        if t: S[k] = b'//'.join(map(sw3_font.sjis, t)); n += 1
        if t and (op in (0x1200, 0x1100) or op == 0x17 and len(t) > 1) and not re.search('[@&*%]', ''.join(t)): S[k] = sw3_lip.squeeze(sw3_lip.half(S[k]))       # dialogue in one byte per letter: memory (sw3_db.ROOM); answers are centred by two-byte codes
    return sw3_db.save(raw, S, (lambda d: sw4_ending.fonts(d, small)) if small else (lambda d: sw4_ending.fonts3(d, S)) if name == 'S1106' and not marker else None) if n else raw


def movie(name, d):
    """English movie, encoded once per change of its subtitles or the tools -> its place in build/cache3"""
    src = b''.join(open('%s/tools/%s.py' % (ROOT, t), 'rb').read() for t in ('sfd', 'sw3_movie')); os.makedirs(ROOT + '/build/cache3', exist_ok=True)
    c = '%s/build/cache3/%s-%s.sfd' % (ROOT, name, hashlib.sha1(src + repr(sw3_movie.subs(name)).encode() + d).hexdigest())
    if not os.path.exists(c):
        for old in glob.glob('%s/build/cache3/%s-*.sfd' % (ROOT, name)): os.remove(old)
        t = '%s.%d' % (c, os.getpid()); open(t + '.in', 'wb').write(d); sw3_movie.sfd.patch(t + '.in', t, sw3_movie.Edit(name, t + '.in')); os.remove(t + '.in'); os.replace(t, c)
    return c


def build(key, marker):
    g = 'sw' + key[1]; E = {} if marker else english(g); D = disc.Disc(key, '%s/build/%s/%s' % (ROOT, g, key))
    b = bytearray(D.read('1ST_READ.BIN')); print(key, 'bytes left for program texts', sw3_exe.program(b, g, sw3_font.widths(), sw3_font.sjis, sw3_font.code)); D.replace('1ST_READ.BIN', bytes(b))
    for f, n in sw3_font.SIZES.items(): D.replace(f, sw3_font.paint(D.read(f), n))
    O = overlays(g)
    for f in sw3_mod.FILES:
        if f in D.g.files: b = bytearray(D.read(f)); sw3_mod.put(b, f, O, g); D.replace(f, bytes(b))
    pairs = []
    for f in list(D.g.files):
        if f[-4:] in ('.SBX', '.SBN'):
            raw = D.read(f); new = script(raw, os.path.basename(f)[:-4], E, marker)
            if new != raw: D.replace(f, new); pairs.append((raw, new))
    if not marker:
        for f in [f for f in D.g.files if f.endswith('.LIP')]: new, left = sw3_lip.patch(D.read(f), pairs, voiced(g)); D.replace(f, new); assert not left, left[:9]
    D.replace('SYSLIST.AFS', sw3_sys.patch(D.read('SYSLIST.AFS'), *(() if g == 'sw3' else (sw3_sys.COMMENT4, 16))))
    if not marker: print(key, 'pictures', sw3_gfx.patch(D, key))
    if not marker and g == 'sw4':                                           # remembered lines before the staff roll
        import sw4_art_memory as A
        for f, d in zip((A.DAT, A.IDX), A.captions(D.read(A.DAT), D.read(A.IDX))): D.replace(f, d)
        for f, d in zip((sw4_ending.DAT, sw4_ending.IDX), sw4_ending.pictures(D.read(sw4_ending.DAT), D.read(sw4_ending.IDX))): D.replace(f, d)
    if not marker and sw4_ending.BIN in D.g.files: D.replace(sw4_ending.BIN, sw4_ending.module(D.read(sw4_ending.BIN), g))          # longer lines in the staff roll
    if not marker and g == 'sw4':                                           # poem and title menu in rows
        import sw4_art_opening, sw4_art_system
        for f, op in ('SLG/G01/E/EV01001EFF00.BE1', sw4_art_opening.mask), ('SYSDATA/TITLEMENU.CBD', sw4_art_system.layout), ('SYSDATA/SYSTEMSEQ.BIN', sw4_art_system.keys): D.replace(f, op(D.read(f)))
    if not marker and g == 'sw4': import sw4_art_mini; D.replace('MINIGAME/GAME0.CSD', sw4_art_mini.layout(D.read('MINIGAME/GAME0.CSD')))          # round and match plates
    if not marker:
        films = {f: ('S4_' if g == 'sw4' else '') + os.path.basename(f)[:-4] for f in D.g.files if f.endswith('.SFD')}; films = {f: n for f, n in films.items() if n in sw3_movie.HEAD or sw3_movie.subs(n)}
        with concurrent.futures.ProcessPoolExecutor(4) as X:
            for f, c in [(f, X.submit(movie, n, D.read(f))) for f, n in films.items()]: D.replace(f, open(c.result(), 'rb').read())
        print(key, 'movies', len(films))
    print(key, 'done, moved', len(D.moved), 'free sectors', D.gap_n)


if __name__ == '__main__':
    for k in sys.argv[1:]:
        if k[0] != '-': build(k, '--marker' in sys.argv)
