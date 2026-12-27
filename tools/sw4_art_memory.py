"""Sakura Wars 4: the remembered lines shown over the picture of the chosen heroine before the staff roll (script S0410; picture numbers 7300 + 10 * heroine + 0..8,
over picture 7000 + 2 * heroine). Texts: text/sw4/memory.tsv, nine for each person, Ogami last. A line is still there when the next one appears, so they stand
in turns above and below each other on the free right side; Ogami's stand left and right in the sky.
captions(CG_ALL1.DAT, GR.IDX) -> both with the English lines. Not in T: these pictures hold only the 64x64 tiles with Japanese on them, sw3_pic.put cannot add the ones the English needs.
CLI: sw4_art_memory.py = self-check; sw4_art_memory.py OUT.png N = the nine lines of person N (0..13) over the picture, two at a time as in the game"""
import multiprocessing
from PIL import ImageChops, ImageFont
from sw3_gfx import *
import prs
from sw3_art_titles import FULL, Z, down, put, shape, soft

DAT, IDX = 'ADVDATA/CG_ALL1.DAT', 'ADVDATA/GR.IDX'
EDGE = 85, 51, 51
KANNA, LENI, OGAMI = 3, 7, 13
GLOW = (2, 3, 34), (1.6, 2.6, 51), (1.2, 2.2, 51), (1.2, 2.2, 85)          # radius, strength, step: the first one whose data fits into the old place


def lines():
    L = [l.split('\t') for l in open(ROOT + '/text/sw4/memory.tsv', encoding='utf-8').read().splitlines()]; assert len(L) == 126
    return [(int(o, 16), t, i // 9, i % 9 % 2) for i, (o, t) in enumerate(L)]


def draw(old, t, who, odd, glow=GLOW[0]):
    L = t.split('|'); size, step = (24, 28) if who == OGAMI else (26, 31); x0, x1 = (20, 626) if who == OGAMI else (344 if who == KANNA and odd else 330, 628)
    M = [shape(l, K, size) + (ImageFont.truetype(K, size * Z).getbbox(l, anchor='ls')[0] / Z,) for l in L]; w = max(m.width / Z + d for m, _, d in M); assert w <= (300 if who == OGAMI else x1 - x0), (t, w)
    b = Image.fromarray(old).getchannel('A').getbbox(); mid = 145 if not odd else 392 if who == LENI else 335         # Leni: below the dog
    if who == OGAMI: x, y = x1 - w if odd else x0, 40
    else: x, y = min(max((b[0] + b[2] - w) / 2, x0), x1 - w), mid + 9 - (len(L) - 1) * step / 2
    m = down(functools.reduce(ImageChops.lighter, (put(m, x + d, y + k * step - a / Z) for k, (m, a, d) in enumerate(M)))); r, s, q = glow
    im = Image.new('RGB', FULL, EDGE); im.paste((255, 255, 255), (0, 0), m); im.putalpha(ImageChops.lighter(soft(m, r, s).point(lambda v: v // q * q), m)); return np.asarray(im)


def pack(r, im):
    """ADCG with a tile for every 64x64 piece of im that is not empty; r = the old one (its head stays)"""
    assert r[8:12] == bytes((64, 0, 64, 0)) and r[16:18] == b'\2\1'
    P = np.zeros((512, 640, 4), 'u1'); P[..., :3] = EDGE; P[:480] = im; L = [(x, y) for x in range(0, 640, 64) for y in range(0, 512, 64) if P[y:y + 64, x:x + 64, 3].any()]
    n = len(L); b = 24 + (16 * n + 31 & ~31); h = bytearray(b + 8192 * n); h[:24] = r[:24]; struct.pack_into('<I', h, 4, n)
    for i, (x, y) in enumerate(L): e = 24 + 16 * i; struct.pack_into('<IIHHI', h, e, i, b + 8192 * i - e, x, y, 1 << 31); sw3_pic.put_texture(h, b + 8192 * i, 2, 1, 64, 64, P[y:y + 64, x:x + 64])
    return bytes(h)


def caption(a):
    """(old block up to the end of its disc sector, text, person, odd) -> (new block of the same length, bytes used)"""
    d, *a = a; r, packed, s = sw3_pic.body(d, 8); e = 16 + s; assert packed and d[8:12] == b'ADCG' and d[e:e + 16] == b'CPRS\0\0\0\0EOFC\0\0\0\0' and not any(d[e + 16:])
    for g in GLOW:
        u = pack(r, draw(sw3_pic.picture(r), *a, g)); z = prs.pack(u); n = len(z) + 8 + 3 & ~3; new = d[:12] + struct.pack('<3I', n, len(u), len(z)) + z + bytes(n - 8 - len(z)) + d[e:e + 16]
        if len(new) <= len(d): return new + bytes(len(d) - len(new)), len(new)
    raise ValueError('no room for ' + a[0])


def captions(d, idx):
    L = lines(); at = [o - 8 for o, *_ in L]; idx = bytearray(idx); w = struct.unpack('<%dI' % (len(idx) // 4), idx[:len(idx) & ~3]); d = bytearray(d); B = []
    for a in at: s, = struct.unpack_from('<I', d, a + 12); B.append(bytes(d[a:a + (s + 32 + 2047 & ~2047)]))
    with multiprocessing.Pool(5) as P: N = P.map(caption, [(b, *l[1:]) for b, l in zip(B, L)])
    for a, b, (new, n) in zip(at, B, N):
        i = w.index(a >> 11); assert 7300 <= w[i - 2] < 7440 and w[i + 1] == struct.unpack_from('<I', b, 12)[0] + 32
        d[a:a + len(b)] = new; struct.pack_into('<I', idx, 4 * i + 4, n)          # number, 0, sector, size
    return bytes(d), bytes(idx)


if __name__ == '__main__':
    d = content('s4', DAT); L = lines()
    if len(sys.argv) > 2:
        w = struct.unpack('<6000I', disc('s4').read(IDX)[:24000]); h = int(sys.argv[2]); i = next(i for i in range(0, 5996, 4) if w[i] == 7000 + 2 * h and not w[i + 1] and w[i + 2] > 1000); bg = Image.fromarray(original('s4:%s@%x#0' % (DAT, (w[i + 2] << 11) + 8))).convert('RGBA'); S = Image.new('RGB', (1930, 1450))
        T9 = [Image.fromarray(sw3_pic.picture(sw3_pic.body(caption((d[o - 8:o - 8 + (struct.unpack_from('<I', d, o + 4)[0] + 32 + 2047 & ~2047)], t, p, k))[0], 8)[0])) for o, t, p, k in L[9 * h:9 * h + 9]]
        for k in range(9):
            a = bg.copy()
            for c in T9[k:k + 2]: a.alpha_composite(c)
            S.paste(a.convert('RGB'), (k % 3 * 645, k // 3 * 484))
        S.save(sys.argv[1]); sys.exit()
    x = disc('s4').read(IDX); e, y = captions(d, x); assert len(e) == len(d) and len(x) == len(y); used = collections.Counter(); keep = np.frombuffer(d, 'u1') != np.frombuffer(e, 'u1')
    for o, t, p, k in L:
        new = sw3_pic.picture(sw3_pic.body(e, o)[0]).astype(int); s = struct.unpack_from('<I', d, o + 4)[0] + 32 + 2047 & ~2047; keep[o - 8:o - 8 + s] = False
        want = [draw(original('s4:%s@%x#0' % (DAT, o)), t, p, k, g).astype(int) for g in GLOW]; g = next(i for i, a in enumerate(want) if np.abs(a[..., 3] - new[..., 3]).max() <= 17); used[g] += 1
    assert not keep.any(); print('ok', len(L), 'lines, glow used:', dict(used))
