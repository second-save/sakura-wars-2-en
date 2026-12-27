"""English discs of Oogami: og_build.py og1 og2 [--marker] -> build/og/KEY/disc.gdi. --marker fills lines without a translation with their number."""
import concurrent.futures, glob, hashlib, importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batches, disc, og_engine, og_movie
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def english(marker=False):
    """{chapter: {number: text}}"""
    batches.GAME = 'og'; U = batches.units('og'); E = {r[0]: r[1] for p in glob.glob(ROOT + '/text/og/en/*.tsv') for r in batches.rows(p)}; o = {}
    for u in U:
        i = u.get('same') or u['id']
        if u.get('same') == '' : continue
        if i not in E:
            assert marker, i; E[i] = '%s The quick brown fox jumps over the lazy dog.' % i if u['form'] == 'dlg' else i
        t = '|'.join(batches.wrap(E[i], *batches.LIM['og'][u['form']]))
        c, n = u['id'].split(':'); o.setdefault(c, {})[int(n)] = t
    return o


def movie(name, d):
    """film with subtitles, encoded once per change of its subtitles or the tools -> its place in build/cache-og"""
    src = b''.join(open('%s/tools/%s.py' % (ROOT, t), 'rb').read() for t in ('sfd', 'og_movie')); os.makedirs(ROOT + '/build/cache-og', exist_ok=True)
    c = '%s/build/cache-og/%s-%s.sfd' % (ROOT, name, hashlib.sha1(src + repr(og_movie.subs(name)).encode() + d).hexdigest())
    if not os.path.exists(c):
        for old in glob.glob('%s/build/cache-og/%s-*' % (ROOT, name)): os.remove(old)
        t = '%s.%d' % (c, os.getpid()); open(t + '.in', 'wb').write(d); og_movie.sfd.patch(t + '.in', t, og_movie.Edit(name, t + '.in')); os.remove(t + '.in'); os.replace(t, c)
    return c


def build(key, marker):
    D = disc.Disc(key, '%s/build/og/%s' % (ROOT, key)); b = bytearray(D.read('1ST_READ.BIN')); og_engine.program(b); D.replace('1ST_READ.BIN', bytes(b))
    raw = D.read('M02_0000.PVR')
    for c, E in english(marker).items():
        D.replace(c + '.MTB', og_engine.script(D.read(c + '.MTB'), E))
        for n in 0, 1: D.replace('%s_000%d.PVR' % (c, n), og_engine.page(raw, n))
    for m in glob.glob(ROOT + '/tools/og_art_*.py'):
        for f, d in importlib.import_module(os.path.basename(m)[:-3]).pictures(D.read).items(): D.replace(f, d)
    if os.path.exists(ROOT + '/text/og/movies.tsv'):
        films = {f: f[:-4] for f in D.g.files if f.endswith('.SFD') and og_movie.subs(f[:-4])}
        with concurrent.futures.ProcessPoolExecutor(4) as X:
            for f, c in [(f, X.submit(movie, n, D.read(f))) for f, n in films.items()]: D.replace(f, open(c.result(), 'rb').read())
    print(key, 'done, moved', len(D.moved), 'free sectors', D.gap_n)


if __name__ == '__main__':
    for k in sys.argv[1:]:
        if k[0] != '-': build(k, '--marker' in sys.argv)
