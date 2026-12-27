"""Redraws the pictures of Sakura 3 and 4 in English. Art files: tools/sw3_art_*.py, sw4_art_*.py. T[name] = function(RGBA image) that draws into it (or returns a new one);
name = DISC:FILE@offset#number of one copy: every picture with the same content, on every disc, gets the new version.
CLI: sw3_gfx.py index | sw3_gfx.py OUT.png WIDTH [part of the name..] = before / after sheet"""
import collections, functools, hashlib, multiprocessing, os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex, sw1_gfx as G, sw3_pic
from gdi import Gdi
ROOT = ex.ROOT
SKIP = r'\.(SFD|SBX|SBN|LIP|DA|WAV|MLT|DRV|HTML?|ADX|CPD)$|(?<!SYSLIST)\.AFS$|NC_ALL|KAO_ALL|(^|/)[^/]*_DP\.BIN|^DP'
T = {}
R, B, S, K, C = G.R, G.B, G.S, G.K, G.C


def key(im): return hashlib.md5(im.tobytes() + str(im.shape).encode()).hexdigest()[:16]


def keys(t):
    R = sw3_pic.scan1(t)
    return [] if isinstance(R, str) else [(i, key(im)) for i, f, k, im in R if im is not None]


def index(disc):
    """[(file, offset, number, key)] of every picture of a disc; slow, kept in build/"""
    p = '%s/build/sw3/pics-%s.tsv' % (ROOT, disc)
    if not os.path.exists(p):
        g = Gdi(ex.disc(disc)); os.makedirs(os.path.dirname(p), exist_ok=True); out = []
        with multiprocessing.Pool(5) as P:
            for fn in sorted(g.files):
                if re.search(SKIP, fn): continue
                d = g.read(fn); F = sw3_pic.find(d)
                for o, R in zip(F, P.imap(keys, ((d[o:o + struct.unpack_from('<I', d, o + 4)[0] + 64], o) for o in F), 4)): out += ['%s\t%x\t%d\t%s\n' % (fn, o, i, k) for i, k in R]
        open(p, 'w').write(''.join(out))
    return [(f, int(o, 16), int(i), k) for f, o, i, k in (l.split('\t') for l in open(p).read().split('\n') if l)]


@functools.cache
def names(disc): return {'%s:%s@%x#%d' % (disc, f, o, i): k for f, o, i, k in index(disc)}


@functools.cache
def disc(k): return Gdi(ex.disc(k))


@functools.lru_cache(2)
def content(d, f): return disc(d).read(f)


def original(name):
    d, f, o, i = re.fullmatch(r'(\w+):(.*)@(\w+)#(\d+)', name).groups(); d = content(d, f); o, i = int(o, 16), int(i)
    return next(im for n, _, _, im in sw3_pic.scan1((d[o:o + struct.unpack_from('<I', d, o + 4)[0] + 64], o)) if n == i)


def english(name):
    im = Image.fromarray(original(name)); return np.asarray((T[name](im) or im).convert('RGBA'))


def patch(D, dk):
    """all redrawn pictures into disc D"""
    load()
    N = {names(n.split(':')[0])[n]: n for n in T}; W = collections.defaultdict(lambda: collections.defaultdict(dict)); done = 0
    for f, o, i, k in index(dk):
        if k in N: W[f][o][i] = N[k]
    for f, O in sorted(W.items(), key=lambda x: -D.g.files[x[0]][1]):          # large files first: they need the free area in one piece
        d = D.read(f)
        for o, I in sorted(O.items(), reverse=True):
            try: d = sw3_pic.put(d, o, {i: english(n) for i, n in I.items()}); done += len(I)
            except ValueError as e: raise ValueError('%s@%x: %s' % (f, o, e))
        D.replace(f, d)
    return done


# --- drawing ------------------------------------------------------------------------------------------------------------------
def word(im, rect, t, fill, stroke=None, sw=0, shadow=None, **k):
    """English over whatever is there, transparent pictures included. shadow = (dx, dy, colour)"""
    k.setdefault('hard', False)
    for dx, dy, f, st in ([(shadow[0], shadow[1], shadow[2], shadow[2] if stroke else None)] if shadow else []) + [(0, 0, fill, stroke)]:
        base = st or (f if isinstance(f, tuple) else f[0]); L = Image.new('RGBA', im.size, base + (0,)); r = tuple(v + (dx, dy)[j % 2] for j, v in enumerate(rect))
        z = G.text(L, r, t, f, st, sw, **k); k['size'] = z; im.alpha_composite(L)


def clear(im, rect): im.paste((0, 0, 0, 0), rect)


def fill(im, rect, hit, grow=2):
    """lettering (hit(rgb) true) replaced by what is around it; keeps transparency"""
    a = im.getchannel('A'); G.inpaint(im, rect, hit, grow); im.putalpha(a)


def dark(v): return lambda a: a.max(-1) < v
def light(v): return lambda a: a.min(-1) > v


def rows(texts, x0, y0, x1, h, step, hit=None, ink=(0, 0, 0), size=None, grow=2, **k):
    """a column of labels: None = leave this row alone"""
    def op(im):
        z = size or min(next(z for z in range(60, 5, -1) if G.lines(t, k.get('font', R), z, k.get('sw', 0), 1.12)[2] <= x1 - x0 - 4 and G.lines(t, k.get('font', R), z, 0, 1.0)[3] <= h) for t in texts if t)
        for i, t in enumerate(texts):
            r = x0, y0 + i * step, x1, y0 + i * step + h
            if t is None: continue
            fill(im, r, hit, grow) if hit else clear(im, r)
            if t: word(im, r, t, ink, size=z, **k)
    return op


def both(*ops):
    def op(im):
        for o in ops: o(im)
    return op


def load():
    """fills T from the art files sw3_art_*.py, sw4_art_*.py"""
    import glob, importlib
    for p in sorted(glob.glob(ROOT + '/tools/sw[34]_art_*.py')): importlib.import_module(os.path.basename(p)[:-3])


if __name__ == '__main__':
    sys.modules['sw3_gfx'] = sys.modules['__main__']; load()
    if sys.argv[1] == 'index': print([len(index(d)) for d in ('s3d1', 's3d2', 's3d3')]); sys.exit()
    P = [(n, original(n), english(n)) for n in T if len(sys.argv) < 4 or any(a in n for a in sys.argv[3:])]; W = int(sys.argv[2]); x = y = row = 0; S = Image.new('RGB', (W, 12000), (90, 110, 90)); D = ImageDraw.Draw(S)
    for n, a, b in P:
        w = a.shape[1] * 2 + 6
        if x + w > W: x = 0; y += row; row = 0
        D.text((x, y), n[:w // 6], fill=(255, 255, 0))
        for k, c in enumerate((a, b)): c = Image.fromarray(c); S.paste(c, (x + k * (a.shape[1] + 2), y + 12), c)
        x += w; row = max(row, a.shape[0] + 14)
    S.crop((0, 0, W, y + row)).save(sys.argv[1]); print(len(P), 'pictures')
