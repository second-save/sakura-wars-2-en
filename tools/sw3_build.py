"""Sakura 3 English build: sw3_build.py s3d1 [s3d2 s3d3] [--marker] -> build/sw3/DISC/disc.gdi. --marker: every message shows its id instead of the text"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batches, disc, sw3_db, sw3_exe, sw3_font, sw3_gfx, sw3_mod, sw3_sys, sw3_text
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def english():
    """{id: English}, following 'same'"""
    E = {}
    for p in glob.glob(ROOT + '/text/sw3/en/*.tsv'):
        for r in batches.rows(p): E[r[0]] = r[1]
    batches.GAME = 'sw3'
    return {u['id']: batches.lines('sw3', u, E[u.get('same', u['id'])]) for u in batches.units('sw3') if u.get('same', u['id']) in E}


def overlays():
    """{id: English} of the overlay texts"""
    E = {r[0]: r[1] for p in glob.glob(ROOT + '/text/sw3m/en/*.tsv') for r in batches.rows(p)}
    return {u['id']: E[u.get('same', u['id'])] for u in batches.units('sw3m') if u.get('same', u['id']) in E}


def script(raw, name, E, marker):
    d, S = sw3_db.load(raw); n = 0
    for k, _, _, jp in sw3_text.strings(raw):
        i = '%s:%d' % (name, k)
        t = ['%s The quick brown fox jumps over' % i.replace(':', '-'), 'the lazy dog. "Voilà, Grand Mère!"'] if marker else E.get(i)
        if t: S[k] = b'//'.join(map(sw3_font.sjis, t)); n += 1
    return sw3_db.save(raw, S) if n else raw


def build(key, marker):
    E = {} if marker else english(); D = disc.Disc(key, '%s/build/sw3/%s' % (ROOT, key))
    b = bytearray(D.read('1ST_READ.BIN')); sw3_exe.text(b, sw3_font.widths()); print(key, 'bytes left for program texts', sw3_exe.messages(b, ROOT + '/text/sw3/exe.tsv', sw3_font.sjis, sw3_font.code)); D.replace('1ST_READ.BIN', bytes(b))
    for f, n in sw3_font.SIZES.items(): D.replace(f, sw3_font.paint(D.read(f), n))
    O = overlays()
    for f in sw3_mod.FILES:
        if f in D.g.files: b = bytearray(D.read(f)); sw3_mod.put(b, f, O); D.replace(f, bytes(b))
    for f in list(D.g.files):
        if f[-4:] in ('.SBX', '.SBN'):
            raw = D.read(f); new = script(raw, os.path.basename(f)[:-4], E, marker)
            if new != raw: D.replace(f, new)
    D.replace('SYSLIST.AFS', sw3_sys.patch(D.read('SYSLIST.AFS')))
    if not marker: print(key, 'pictures', sw3_gfx.patch(D, key))
    print(key, 'done, moved', len(D.moved), 'free sectors', D.gap_n)


if __name__ == '__main__':
    for k in sys.argv[1:]:
        if k[0] != '-': build(k, '--marker' in sys.argv)
