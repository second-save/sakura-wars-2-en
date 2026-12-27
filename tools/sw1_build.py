"""Build the English Sakura 1 discs: sw1_build.py [DISC..] (s1d1 s1d2) -> build/sw1/DISC/disc.gdi"""
import functools, glob, hashlib, multiprocessing, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batches, pfs, sw1_db, sw1_exe, sw1_font, sw1_gfx, sw1_movie, sw1_text
from disc import Disc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = ROOT + '/work/cache'
# read once, with the modules: editing a tool during a build must not store old pictures under the new key
SRC = {t: open('%s/tools/%s.py' % (ROOT, t), 'rb').read() for t in ('sw1_gfx', 'sw1_spr', 'sfd', 'sw1_movie')}


@functools.cache
def english():
    """{(Japanese, speaker): (form, English)}"""
    E = {r[0]: r[1] for p in glob.glob(ROOT + '/text/sw1/en/*.tsv') for r in batches.rows(p)}
    return {(u['jp'], u['spk']): (u['form'], E[u.get('same', u['id'])]) for u in batches.units('sw1')}


@functools.lru_cache(None)
def lay(form, t):
    if form == 'choice':
        o = t.split('|')
    else:
        # option lists filed as dialogue keep one option per line; everything else is wrapped to 3 lines
        o = batches.wrap(t, *batches.LIM['sw1']['dlg']) or t.split('|')
    return '$$'.join(o).encode('cp932')


def table(tbl, script):
    """One message table in English"""
    if script is None:
        r, lip = sw1_text.parse(tbl)
        recs = [(i, o, t.decode('cp932', 'replace'), l, 'battle', 'dlg') for i, o, t, l in r]
    else:
        recs, lip, _ = sw1_db.adv(tbl, script)
        r = sw1_text.parse(tbl)[0]
    E, out = english(), []
    for (i, o, s, tail, spk, form), raw in zip(recs, r):
        out.append((i, o, lay(*E[s, spk]) if sw1_db.translatable(s) else raw[2], tail))
    return sw1_text.build(out, lip)


def gfx(job):
    name, d, slg = job
    k = os.path.splitext(os.path.basename(name))[0].upper()
    if k not in sw1_gfx.T and 'SLG:' + k not in sw1_gfx.T:
        return None
    c = '%s/%s' % (CACHE, hashlib.sha1(b'2' + SRC['sw1_gfx'] + SRC['sw1_spr'] + name.encode() + b'\1' * slg + d).hexdigest())
    if not os.path.exists(c):
        o = sw1_gfx.patch(name, d, slg)
        open(c + '.tmp%d' % os.getpid(), 'wb').write(o); os.replace(c + '.tmp%d' % os.getpid(), c)
    o = open(c, 'rb').read()
    return o if o != d else None


def movie(job):
    """English movie, or None when it has nothing to translate; encoded once per change of its subtitles or the tools"""
    name, d = job; num = int(name[-7:-4])
    lines = sw1_movie.subs(num)
    if not lines and num not in sw1_movie.TITLES:
        return None
    c = '%s/%s.sfd' % (CACHE, hashlib.sha1(SRC['sfd'] + SRC['sw1_movie'] + repr((num, lines)).encode() + d).hexdigest())
    if not os.path.exists(c):
        t = '%s.%d' % (c, os.getpid())
        open(t + '.in', 'wb').write(d); sw1_movie.sfd.patch(t + '.in', t, sw1_movie.Edit(num, t + '.in')); os.remove(t + '.in'); os.replace(t, c)
    return open(c, 'rb').read()


def build(key, pool):
    D = Disc(key, '%s/build/sw1/%s' % (ROOT, key))
    D.replace('1ST_READ.BIN', sw1_exe.patch(D.read('1ST_READ.BIN')))
    D.replace('SAKURA0/FONT/FONTALL.FNT', sw1_font.patch(D.read('SAKURA0/FONT/FONTALL.FNT'), keep='0123456789:/.%-'))
    D.replace('SAKURA0/FONT/ENDING.FNT', sw1_font.patch(D.read('SAKURA0/FONT/ENDING.FNT')))
    d = D.read('SAKURA1/ADVMACRO.PFS'); m = pfs.members(d)
    D.replace('SAKURA1/ADVMACRO.PFS', pfs.rebuild(d, {n: table(b, m[n.replace('tbl', '')]) for n, b in m.items() if n.endswith('tbl.bin')}))
    new = {}                                    # archive -> {member: data}
    d = D.read('SAKURA2/SLGMAP.PFS')
    new['SAKURA2/SLGMAP.PFS'] = {n: table(b, None) for n, b in pfs.members(d).items() if n[:1] == 'm' and n.endswith('mes.bin')}
    jobs, where = [], []
    for f in D.g.files:
        if f.upper().endswith('.SPR'):
            jobs.append((f, D.read(f), False)); where.append((f, None))
        elif f.endswith('.PFS'):
            for n, b in pfs.members(D.read(f)).items():
                if n.lower().endswith('.spr'):
                    jobs.append((n, b, 'SLGSYS' in f)); where.append((f, n))
    done = set()
    for (f, n), b, j in zip(where, pool.map(gfx, jobs, 4), jobs):
        if b is None:
            continue
        done.add(os.path.splitext(os.path.basename(j[0]))[0].upper())
        if n is None:
            D.replace(f, b)
        else:
            new.setdefault(f, {})[n] = b
    for f, m in new.items():
        D.replace(f, pfs.rebuild(D.read(f), m))
    mv = [f for f in D.g.files if '/MOVIE1' in f or '/MOVIE0' in f]
    for f, o in zip(mv, pool.imap(movie, ((f, D.read(f)) for f in mv), 1)):
        if o:
            D.replace(f, o)
    print(key, 'moved:', D.moved, '| images:', len(done), '| not on this disc:', sorted({k.replace('SLG:', '') for k in sw1_gfx.T} - done))
    return D


if __name__ == '__main__':
    os.makedirs(CACHE, exist_ok=True)
    with multiprocessing.Pool(6) as pool:
        for key in sys.argv[1:] or ['s1d1', 's1d2']:
            build(key, pool)
