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
