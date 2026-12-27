"""English discs of Oogami: og_build.py og1 og2 [--marker] -> build/og/KEY/disc.gdi. --marker fills lines without a translation with their number."""
import glob, importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batches, disc, og_engine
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


def build(key, marker):
    D = disc.Disc(key, '%s/build/og/%s' % (ROOT, key)); b = bytearray(D.read('1ST_READ.BIN')); og_engine.program(b); D.replace('1ST_READ.BIN', bytes(b))
    raw = D.read('M02_0000.PVR')
    for c, E in english(marker).items():
        D.replace(c + '.MTB', og_engine.script(D.read(c + '.MTB'), E))
        for n in 0, 1: D.replace('%s_000%d.PVR' % (c, n), og_engine.page(raw, n))
    for m in glob.glob(ROOT + '/tools/og_art_*.py'):
        for f, d in importlib.import_module(os.path.basename(m)[:-3]).pictures(D.read).items(): D.replace(f, d)
    print(key, 'done, moved', len(D.moved), 'free sectors', D.gap_n)


if __name__ == '__main__':
    for k in sys.argv[1:]:
        if k[0] != '-': build(k, '--marker' in sys.argv)
