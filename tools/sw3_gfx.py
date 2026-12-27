"""Redraws the pictures of Sakura 3 in English. T[name] = function(RGBA image) that draws into it (or returns a new one);
name = DISC:FILE@offset#number of one copy: every picture with the same content, on every disc, gets the new version.
CLI: sw3_gfx.py index | sw3_gfx.py OUT.png WIDTH [part of the name..] = before / after sheet"""
import collections, functools, hashlib, multiprocessing, os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex, sw3_pic
from gdi import Gdi
ROOT = ex.ROOT
SKIP = r'\.(SFD|SBX|SBN|LIP|DA|WAV|MLT|DRV|HTML?|AFS|ADX|CPD)$|NC_ALL|KAO_ALL|(^|/)[^/]*_DP\.BIN|^DP'
T = {}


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


def original(name):
    d, f, o, i = re.fullmatch(r'(\w+):(.*)@(\w+)#(\d+)', name).groups(); d = disc(d).read(f); o, i = int(o, 16), int(i)
    return next(im for n, _, _, im in sw3_pic.scan1((d[o:o + struct.unpack_from('<I', d, o + 4)[0] + 64], o)) if n == i)


def english(name):
    im = Image.fromarray(original(name)); return np.asarray((T[name](im) or im).convert('RGBA'))


def patch(D, dk):
    """all redrawn pictures into disc D"""
    N = {names(n.split(':')[0])[n]: n for n in T}; W = collections.defaultdict(lambda: collections.defaultdict(dict)); done = 0
    for f, o, i, k in index(dk):
        if k in N: W[f][o][i] = N[k]
    for f, O in W.items():
        d = D.read(f)
        for o, I in O.items():
            try: d = sw3_pic.put(d, o, {i: english(n) for i, n in I.items()}); done += len(I)
            except ValueError as e: raise ValueError('%s@%x: %s' % (f, o, e))
        D.replace(f, d)
    return done


if __name__ == '__main__':
    if sys.argv[1] == 'index': print([len(index(d)) for d in ('s3d1', 's3d2', 's3d3')]); sys.exit()
    P = [(n, original(n), english(n)) for n in T if len(sys.argv) < 4 or any(a in n for a in sys.argv[3:])]; W = int(sys.argv[2]); x = y = row = 0; S = Image.new('RGB', (W, 12000), (90, 110, 90)); D = ImageDraw.Draw(S)
    for n, a, b in P:
        w = a.shape[1] * 2 + 6
        if x + w > W: x = 0; y += row; row = 0
        D.text((x, y), n[:w // 6], fill=(255, 255, 0))
        for k, c in enumerate((a, b)): c = Image.fromarray(c); S.paste(c, (x + k * (a.shape[1] + 2), y + 12), c)
        x += w; row = max(row, a.shape[0] + 14)
    S.crop((0, 0, W, y + row)).save(sys.argv[1]); print(len(P), 'pictures')
