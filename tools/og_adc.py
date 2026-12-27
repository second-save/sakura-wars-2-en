"""Oogami: pictures put together from pieces. X_A.BIN holds "adc\\x1a" groups: quads (w, h, cx, cy, u1, v1, u2, v2, texture, attribute; 20 bytes; u, v in 1/256 of the texture)
and frames = words: 01xx + (first quad | number - 1 << 12) draws a run of quads, 02xx ends, others are attributes. X_B.BIN holds the textures.  CLI: og_adc.py DISC REGEX -> work/ogf/FILE.png (every frame with its number)"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
import sw3_pic as P
MARK = b'adc\x1a'


class Adc:
    def __init__(s, d, o):
        s.at = o; h = struct.unpack_from('<13I', d, o); s.nq, s.q, s.nf, s.f = h[8:12]; s.ntex = h[6]
        s.quads = [list(struct.unpack_from('<8h2H', d, o + s.q + 20 * i)) for i in range(s.nq)]; s.frames = []
        s.names = [d[o + a:d.index(b'\0', o + a)].decode() for a, in (struct.unpack_from('<I', d, o + h[7] + 12 * i) for i in range(s.ntex))]
        for a in struct.unpack_from('<%dI' % s.nf, d, o + s.f):
            F, p = [], o + a
            while (w := struct.unpack_from('<H', d, p)[0]) >> 8 != 2:
                p += 2
                if w >> 8 == 1: v, = struct.unpack_from('<H', d, p); p += 2; F += range(v & 4095, (v & 4095) + (v >> 12) + 1)
            s.frames.append(F)


def adcs(d): return [Adc(d, m.start()) for m in re.finditer(re.escape(MARK), d)]


def palettes(d): return [np.frombuffer(d, '<u2', struct.unpack_from('<H', d, m.start() + 14)[0], m.start() + 16) for m in re.finditer(b'PVPL', d) if m.start() + 16 < len(d)]




def tex(d, i, pal=None):
    """texture at the PVRT offset i -> RGBA array"""
    f, k = d[i + 8], d[i + 9]; w, h = struct.unpack_from('<HH', d, i + 12); a = i + 16
    if k in (5, 6, 7, 8):
        q = np.frombuffer(d, np.uint8, w * h // (2 if k < 7 else 1), a); q = np.stack([q & 15, q >> 4], 1).ravel() if k < 7 else q; q = q[P.tw(w, h)]
        if pal is None: q = q * (17 if k < 7 else 1); return np.dstack([q, q, q, np.where(q, 255, 0)]).astype(np.uint8)
        c = P.rgba(pal, f).reshape(-1, 4); return c[np.minimum(q, len(c) - 1)]
    return P.texture(bytes(d), a, f, k, w, h)


def sheets(d):
    """textures of a file with the palette that follows them"""
    T = [m.start() for m in re.finditer(b'PVRT', d) if d[m.start() + 9] in (1, 2, 3, 4, 5, 6, 7, 8, 9, 13, 16)]; L = [m.start() for m in re.finditer(b'PVPL', d) if struct.unpack_from('<H', d, m.start() + 14)[0] in (16, 32, 256)]; o = []
    for t in T:
        pal = None
        if d[t + 9] in (5, 6, 7, 8):
            size = np.prod(struct.unpack_from('<HH', d, t + 12)) // (2 if d[t + 9] < 7 else 1); l = [x for x in L if x >= t + 16 + size]
            if l: pal = np.frombuffer(d, '<u2', struct.unpack_from('<H', d, l[0] + 14)[0], l[0] + 16)
        o.append((t, tex(d, t, pal)))
    return o


def box(a, n):
    F = a.frames[n]
    if not F: return None
    q = [a.quads[i] for i in F]; return min(-x[2] for x in q), min(-x[3] for x in q), max(-x[2] + x[0] for x in q), max(-x[3] + x[1] for x in q)


def draw(a, n, S):
    """frame n; S = textures (arrays) of the group"""
    x0, y0, x1, y1 = box(a, n); im = Image.new('RGBA', (max(1, x1 - x0), max(1, y1 - y0)))
    for i in a.frames[n]:
        w, h, cx, cy, u, v, u2, v2, t, _ = a.quads[i]
        if t >= len(S) or w < 1 or h < 1: continue
        T = S[t]; kx, ky = T.shape[1] / 256, T.shape[0] / 256; u, v, u2, v2 = [c & 255 for c in (u, v)] + [(c - 1 & 255) + 1 for c in (u2, v2)]
        p = Image.fromarray(T).crop((int(min(u, u2) * kx), int(min(v, v2) * ky), int(max(u, u2) * kx), int(max(v, v2) * ky)))
        if p.width and p.height: im.alpha_composite(p.resize((w, h)), (-cx - x0, -cy - y0))
    return im


def encode(d, t, im, pal=None):
    """write the RGBA array im over the texture at PVRT offset t (same size); d = bytearray"""
    f, k = d[t + 8], d[t + 9]; h, w = im.shape[:2]; a = t + 16
    if k in (5, 6, 7, 8):
        c = P.rgba(pal, f).reshape(-1, 4).astype(int) if pal is not None else np.arange(16 if k < 7 else 256)[:, None] * (17 if k < 7 else 1) * (1, 1, 1, 0) + (0, 0, 0, 255) * (np.arange(16 if k < 7 else 256)[:, None] > 0); c = c[:16 if k < 7 else 256]
        v, n = np.unique(im.reshape(-1, 4), axis=0, return_inverse=True); v = v.astype(int); pre = lambda x: np.concatenate([x[:, :3] * x[:, 3:] / 255, x[:, 3:]], 1)
        x, y = pre(v), pre(c); q = np.concatenate([((x[i:i + 4096, None] - y[None]) ** 2).sum(2).argmin(1) for i in range(0, len(x), 4096)])[n.ravel()].reshape(h, w)
        o = np.zeros(w * h, np.uint8); o[P.tw(w, h).ravel()] = q.ravel(); o = o[::2] | o[1::2] << 4 if k < 7 else o; d[a:a + len(o)] = o.tobytes()
    else: P.put_texture(d, a, f, k, w, h, im)


def words(arr, most, gap=5):
    """columns [from, to) of the words of a line; the closest ones are joined until there are at most `most`"""
    on = np.pad(arr[..., 3].any(0), 1); e = np.flatnonzero(on[1:] != on[:-1]); W = [list(p) for p in zip(e[::2], e[1::2])]
    while len(W) > 1:
        k = min(range(len(W) - 1), key=lambda i: W[i + 1][0] - W[i][1])
        if W[k + 1][0] - W[k][1] >= gap and len(W) <= most: break
        W[k][1] = W.pop(k + 1)[1]
    return W if all(b - a <= 254 for a, b in W) else []


def line(t, font, fill=(0, 0, 0, 255), space=7, **kw):
    """one line of text; words start on whole dots, so that equal words are equal pictures"""
    B = [font.getbbox(w, anchor='ls', stroke_width=kw.get('stroke_width', 0)) for w in t.split(' ')]; up = max(int(font.getbbox('Áj', anchor='ls')[3] * 0 - font.getbbox('Áj', anchor='ls')[1]) + 4, 1); h = up + font.getbbox('Áj', anchor='ls')[3] + 4; im = Image.new('RGBA', (sum(b[2] - b[0] + space + 2 for b in B), h), fill[:3] + (0,)); x = 1
    for w, b in zip(t.split(' '), B): ImageDraw.Draw(im).text((x - b[0], up), w, font=font, fill=fill, anchor='ls', **kw); x += b[2] - b[0] + space
    return im


class Pair:
    """A and B file of one screen. text() replaces the picture of a frame; done() packs the new pictures into the texture area that only replaced frames used -> (A, B)"""
    def __init__(s, a, b=None):
        s.a, s.b = bytearray(a), bytearray(b if b is not None else a); s.one = b is None; s.G = adcs(s.a); s.T = sheets(s.b); s.S = [t.copy() for _, t in s.T]; s.new = []; k = 0; s.first = []
        for g in s.G: s.first.append(k); k += g.ntex if k + g.ntex < len(s.S) else 0

    def frame(s, g, n): return draw(s.G[g], n, s.S[s.first[g]:])
    def box(s, g, n): return box(s.G[g], n)

    def text(s, g, n, im, x=None, y=None, keep=(), wide=0):
        """im (RGBA) at x, y (screen position from the origin of the frame; default: where the old picture starts); keep = numbers (within the frame) of quads that stay;
        the picture is cut at the gaps between words (equal words share their place), or with `wide` into strips of that many dots (at most 254)"""
        b = s.box(g, n); s.new.append((g, n, im.convert('RGBA'), b[0] if x is None else x, b[1] if y is None else y, set(keep), wide))

    def done(s):
        old = {(g, q) for g, n, _, _, _, keep, _ in s.new for j, q in enumerate(s.G[g].frames[n]) if j not in keep}; free = []
        def area(g, q):
            w, h, _, _, u, v, u2, v2, t, _ = s.G[g].quads[q]; i = s.first[g] + t
            if i >= len(s.S): return None
            ky, kx = s.S[i].shape[0] / 256, s.S[i].shape[1] / 256; u, v = u & 255, v & 255; u2, v2 = (u2 - 1 & 255) + 1, (v2 - 1 & 255) + 1; return i, int(min(u, u2) * kx), int(min(v, v2) * ky), int(max(u, u2) * kx), int(max(v, v2) * ky)
        M = [np.zeros(t.shape[:2], bool) for t in s.S]
        for g, q in old:
            if r := area(g, q): i, x, y, X, Y = r; M[i][y:Y, x:X] = True
        for g, a in enumerate(s.G):
            used = {q for F in a.frames for q in F}
            for q in range(a.nq):
                if (g, q) not in old and q in used and (r := area(g, q)): i, x, y, X, Y = r; M[i][y:Y, x:X] = False
        for i, m in enumerate(M): s.S[i][m] = 0
        def place(g, tile):
            """room for a tile in a texture of the group (first fit)"""
            h, w = tile.shape[:2]
            for i in range(s.first[g], s.first[g] + s.G[g].ntex):
                H, W = M[i].shape; sx, sy = max(1, W // 256), max(1, H // 256); hh, ww = -(-h // sy) * sy, -(-w // sx) * sx
                if hh > H or ww > W: continue
                I = np.pad((~M[i]).astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0))); R = (I[hh:, ww:] - I[:-hh, ww:] - I[hh:, :-ww] + I[:-hh, :-ww])[::sy, ::sx] == 0; at = np.argwhere(R)
                if len(at): y, x = at[0] * (sy, sx); M[i][y:y + hh, x:x + ww] = False; s.S[i][y:y + h, x:x + w] = tile; return i, x * 256 // W, y * 256 // H, (x + ww) * 256 // W, (y + hh) * 256 // H, ww, hh
            raise ValueError('no room in group %d for a piece of %dx%d' % (g, w, h))
        job, need = [], {}
        for g, n, im, x0, y0, keep, wide in s.new:
            slots = [q for j, q in enumerate(s.G[g].frames[n]) if j not in keep]; arr = np.asarray(im); L = []
            xs = np.flatnonzero(arr[..., 3].any(0)); cuts = words(arr, len(slots)) if not wide else [(i, min(i + wide, xs[-1] + 1)) for i in range(xs[0], xs[-1] + 1, wide)] if len(xs) else []
            if len(cuts) > len(slots) or len(xs) and not cuts: raise ValueError('group %d frame %d has %d quads' % (g, n, len(slots)))
            for i, j in cuts:
                t = arr[:, i:j]; ys = np.flatnonzero(t[..., 3].any(1))
                if len(ys): t = t[ys[0]:ys[-1] + 1]; k = s.first[g], t.tobytes(), t.shape; need[k] = g, t; L.append((k, x0 + i, y0 + ys[0]))
            job.append((g, slots, L))
        have = {k: place(*need[k]) for k in sorted(need, key=lambda k: (-k[2][0], -k[2][1]))}
        for g, slots, L in job:
            a = s.G[g]
            for k, q in enumerate(slots):
                Q = a.quads[q]
                if k < len(L): (i, u, v, u2, v2, w, h), x, y = have[L[k][0]], *L[k][1:]; Q[:9] = [w, h, -x, -y, u, v, u2, v2, i - s.first[g]]
                else: Q[:2] = [0, 0]
                struct.pack_into('<8h2H', s.a, a.at + a.q + 20 * q, *Q)
        if s.one: s.b = s.a
        for i, (t, was) in enumerate(s.T):
            if (s.S[i] != was).any(): encode(s.b, t, s.S[i], s.pal(t))
        return bytes(s.a), bytes(s.b)

    def pal(s, t):
        d = s.b
        if d[t + 9] not in (5, 6, 7, 8): return None
        size = int(np.prod(struct.unpack_from('<HH', d, t + 12))) // (2 if d[t + 9] < 7 else 1); l = [m.start() for m in re.finditer(b'PVPL', d) if m.start() >= t + 16 + size and struct.unpack_from('<H', d, m.start() + 14)[0] in (16, 32, 256)]
        return np.frombuffer(bytes(d), '<u2', struct.unpack_from('<H', d, l[0] + 14)[0], l[0] + 16) if l else None


if __name__ == '__main__':
    import ex; from gdi import Gdi
    g = Gdi(ex.disc(sys.argv[1])); os.makedirs('work/ogf', exist_ok=True)
    for f in sorted(g.files):
        if not re.search(sys.argv[2], f) or not f.endswith(('.BIN', '.BN2')): continue
        d = g.read(f); A = adcs(d)
        if not A: continue
        b = re.sub(r'A(\d?\.)|_AC|_A', lambda m: 'B' + m[1] if m[1] else '_BC' if m[0] == '_AC' else '_B', f, count=1); S = sheets(g.read(b)) if b in g.files and b != f else sheets(d)
        print(f, b, 'textures', [(hex(t), x.shape[1], x.shape[0]) for t, x in S], 'groups', [(hex(a.at), a.nq, a.nf, a.names) for a in A])
        W = 1500; im = Image.new('RGB', (W, 6000), (70, 90, 70)); D = ImageDraw.Draw(im); x = y = r = 0; k = 0
        for j, a in enumerate(A):
            for n in range(a.nf):
                if not a.frames[n]: continue
                p = draw(a, n, [t for _, t in S][k:])
                if p.width > 700 or p.height > 500: p.thumbnail((400, 300))
                if x + max(p.width, 40) > W: x = 0; y += r + 13; r = 0
                if y + p.height + 13 > 6000: break
                D.text((x, y), '%d.%d' % (j, n), fill=(255, 255, 0)); im.paste(p, (x, y + 11), p); x += max(p.width, 40) + 4; r = max(r, p.height)
            k += a.ntex if k + a.ntex < len(S) else 0
        im.crop((0, 0, W, y + r + 14)).save('work/ogf/%s.png' % f.replace('.', '_'))
