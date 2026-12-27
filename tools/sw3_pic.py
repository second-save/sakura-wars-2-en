"""Sakura 3 pictures. ADCG = one picture in tiles, BPV1 = list of textures; head: tag, size, unpacked size, packed size, PRS data (or not packed: tag, size, data).
sw3_pic.py scan s3d1 OUTDIR = every picture as PNG + list.tsv; self-check without arguments"""
import os, re, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prs


def tw(w, h):
    """index of each pixel in twiddled order (rectangles = squares side by side)"""
    n = min(w, h); y, x = np.mgrid[:h, :w]; a = np.zeros((h, w), int)
    for b in range(n.bit_length() - 1): a |= (y >> b & 1) << 2 * b | (x >> b & 1) << 2 * b + 1
    return a + (x // n + y // n) * n * n


def rgba(p, f):
    p = p.astype(int)
    if f == 1: c = p >> 11, p >> 5 & 63, p & 31, p * 0 + 1; m = 31, 63, 31, 1
    elif f == 0: c = p >> 10 & 31, p >> 5 & 31, p & 31, p >> 15; m = 31, 31, 31, 1
    else: c = p >> 8 & 15, p >> 4 & 15, p & 15, p >> 12; m = 15, 15, 15, 15
    return np.dstack([a * 255 // b for a, b in zip(c, m)]).astype(np.uint8)


def pixels(a, f):
    """rgba -> 16-bit colours"""
    a = a.astype(int); q = lambda k, m: (a[..., k] * m + 127) // 255
    if f == 1: return (q(0, 31) << 11 | q(1, 63) << 5 | q(2, 31)).astype('<u2')
    if f == 0: return ((a[..., 3] > 127) << 15 | q(0, 31) << 10 | q(1, 31) << 5 | q(2, 31)).astype('<u2')
    return (q(3, 15) << 12 | q(0, 15) << 8 | q(1, 15) << 4 | q(2, 15)).astype('<u2')


def body(d, o):
    """(data, packed?, length in the file) of the container at o"""
    s, u, c = struct.unpack_from('<III', d, o + 4)
    if d[o:o + 4] == b'PVRT': return bytes(d[o + 8:o + 8 + s]), False, s
    if 8 < u < 1 << 24 and c <= s: return prs.unpack(d[o + 16:o + 16 + c], u), True, s
    return bytes(d[o + 8:o + 8 + s]), False, s


def pvrt(r): return [(0, 8, r[0], r[1], *struct.unpack_from('<HH', r, 4))]          # plain texture: colour, layout, w, h, data


def textures(r):
    """(number, data offset, colour format, layout, w, h) of a BPV1"""
    f, n = struct.unpack_from('<II', r, 0)
    for i in range(n):
        o, = struct.unpack_from('<I', r, f + 12 * i); a, c, k, w, h = struct.unpack_from('<I2xBB8xII', r, o)
        yield i, a, c, k, w, h


def books(k, w): return 256 if k < 16 else 16 if w <= 16 else 32 if w == 32 else 128 if w == 64 else 256         # entries of a code book
def size(k, w, h): return books(k, w) * 8 + w * h // 4 if k in (3, 16) else w * h * 2


def texture(r, a, f, k, w, h):
    if k in (2, 18): a += 6 + 2 * ((w * w - 1) // 3)            # smaller copies first
    if k in (1, 2, 13, 18): return rgba(np.frombuffer(r, '<u2', w * h, a)[tw(w, h)], f)
    if k == 9: return rgba(np.frombuffer(r, '<u2', w * h, a).reshape(h, w), f)
    if k in (3, 4, 16, 17):
        n = books(k, w)
        B = np.frombuffer(r, '<u2', n * 4, a).reshape(n, 4); I = np.frombuffer(r, 'u1', w * h // 4, a + n * 8 + (1 + (w * w // 4 - 1) // 3 if k in (4, 17) else 0))[tw(w // 2, h // 2)]
        p = np.zeros((h, w), 'u2')
        for q, (y, x) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))): p[y::2, x::2] = B[I, q]
        return rgba(p, f)


def tiles(r):
    """(data offset, x, y) of the tiles of an ADCG"""
    n, = struct.unpack_from('<I', r, 4)
    for i in range(n): o = 24 + 16 * i; a, x, y = struct.unpack_from('<IHH', r, o + 4); yield o + a, x, y


def picture(r):
    tws, ths = struct.unpack_from('<HH', r, 8); w, h = struct.unpack_from('<HH', r, 20); im = np.zeros((h + ths, w + tws, 4), np.uint8)
    for a, x, y in tiles(r): im[y:y + ths, x:x + tws] = texture(r, a, r[16], r[17], tws, ths)
    return im[:h, :w]


def vq(p, n, f):
    """16-bit picture -> (code book, indices h/2 x w/2): the n most useful 2x2 blocks"""
    h, w = p.shape; q = np.stack([p[0::2, 0::2], p[1::2, 0::2], p[0::2, 1::2], p[1::2, 1::2]], -1).reshape(-1, 4)
    u, inv, cnt = np.unique(q, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
    if len(u) <= n: return np.vstack([u, np.zeros((n - len(u), 4), 'u2')]).astype('<u2'), inv.reshape(h // 2, w // 2)
    V = rgba(u, f).astype(np.float32); V[..., :3] *= V[..., 3:] / 255; V = V.reshape(len(u), -1)
    C = V[np.argsort(-cnt, kind='stable')[:1]]; far = ((V - C[0]) ** 2).sum(1)
    while len(C) < n: k = np.argmax(far * np.sqrt(cnt)); C = np.vstack([C, V[k]]); far = np.minimum(far, ((V - V[k]) ** 2).sum(1))
    for _ in range(12):
        D = (V ** 2).sum(1)[:, None] - 2 * V @ C.T + (C ** 2).sum(1); m = D.argmin(1); W = np.bincount(m, cnt, n)
        S = np.stack([np.bincount(m, cnt * V[:, j], n) for j in range(V.shape[1])], 1); C = np.where(W[:, None] > 0, S / np.maximum(W, 1)[:, None], C)
    D = (V ** 2).sum(1)[:, None] - 2 * V @ C.T + (C ** 2).sum(1); m = D.argmin(1)
    best = np.array([np.flatnonzero(m == k)[np.argmin(D[m == k, k])] if (m == k).any() else 0 for k in range(n)])        # a real block for each entry, so colours stay in the format
    return u[best].astype('<u2'), m[inv].reshape(h // 2, w // 2)


def put_texture(r, a, f, k, w, h, im):
    """image into the unpacked data r (bytearray)"""
    p = pixels(im, f)
    if k in (1, 13): out = np.zeros(w * h, '<u2'); out[tw(w, h)] = p; r[a:a + w * h * 2] = out.tobytes()
    elif k == 9: r[a:a + w * h * 2] = p.tobytes()
    elif k == 18:            # smaller copies first, each half the size of the next
        I = Image.fromarray(np.asarray(im)); a += 6 + 2 * ((w * w - 1) // 3)
        while w: put_texture(r, a, f, 1, w, w, np.asarray(I.resize((w, w), Image.BOX))); w //= 2; a -= w * w * 2
    elif k in (3, 16):
        n = books(k, w)
        B, I = vq(p, n, f); out = np.zeros(w * h // 4, 'u1'); out[tw(w // 2, h // 2)] = I; r[a:a + n * 8 + w * h // 4] = B.tobytes() + out.tobytes()
    elif k == 4:            # one code book for the picture and its smaller copies (data of the w copy starts after the smaller ones)
        L = [w >> i for i in range(w.bit_length() - 1)]; P = [pixels(np.asarray(Image.fromarray(im).resize((x, x), Image.BOX)), f) for x in L]
        B, I = vq(np.vstack([q.reshape(-1, 2, x // 2, 2).transpose(0, 2, 1, 3).reshape(-1, 2, 2).reshape(-1, 2) for q, x in zip(P, L)]), 256, f); I = I.ravel(); r[a:a + 2048] = B.tobytes(); n = 0
        for x in L:
            out = np.zeros(x * x // 4, 'u1'); out[tw(x // 2, x // 2)] = I[n:n + x * x // 4].reshape(x // 2, x // 2); b = a + 2048 + 1 + (x * x // 4 - 1) // 3; r[b:b + len(out)] = out.tobytes(); n += len(out)
    else: raise ValueError('layout %d cannot be written' % k)


def put(d, o, ims):
    """file d with new pictures {number: rgba array} in the container at o; later containers may move, so work from the end of the file"""
    r, packed, s = body(d, o); r = bytearray(r)
    if d[o:o + 4] == b'ADCG':
        tws, ths = struct.unpack_from('<HH', r, 8); h, w = ims[0].shape[:2]; old, new = np.zeros((2, h + ths, w + tws, 4), np.uint8); old[:h, :w] = picture(r); new[:h, :w] = ims[0]; T = list(tiles(r))
        for i, (a, x, y) in enumerate(T):
            q = slice(y, y + ths), slice(x, x + tws)
            if (new[q] != old[q]).any():
                if sum(a == b for b, _, _ in T) > 1:          # equal tiles are stored once: this one gets its own data at the end
                    n = size(r[17], tws, ths); struct.pack_into('<I', r, 24 + 16 * i + 4, len(r) - 24 - 16 * i); T[i] = len(r), x, y; r += r[a:a + n]; a = T[i][0]
                t = new[q].copy(); t[max(0, h - y):] = texture(r, a, r[16], r[17], tws, ths)[max(0, h - y):]; put_texture(r, a, r[16], r[17], tws, ths, t)
    else:
        for i, a, f, k, w, h in pvrt(r) if d[o:o + 4] == b'PVRT' else textures(r):
            if i in ims: put_texture(r, a, f, k, w, h, np.asarray(ims[i]))
    if not packed: return d[:o + 8] + bytes(r) + d[o + 8 + s:]
    z = prs.pack(bytes(r)); d = d[:o + 8] + struct.pack('<I', len(r)) + d[o + 12:]
    if len(z) > s - 8:           # chunks follow each other up to EOFC: move them, into the padding of the disc sector or by a longer file
        e = o + 8 + s; n = len(z) + 8 + 3 & ~3
        while d[e:e + 4] != b'EOFC': assert d[e:e + 4].isalnum(), 'no chain'; e += 8 + struct.unpack_from('<I', d, e + 4)[0]
        e += 8; new = d[o:o + 4] + struct.pack('<I', n) + d[o + 8:o + 12] + struct.pack('<I', len(z)) + z + bytes(n - 8 - len(z)) + d[o + 8 + s:e]
        if e == len(d): return d[:o] + new
        room = -e % 2048
        if any(d[e:e + room]) or n - s > room: raise ValueError('packed %d bytes, room for %d + %d' % (len(z), s - 8, room))
        return d[:o] + new + bytes(room - n + s) + d[e + room:]
    return d[:o + 12] + struct.pack('<I', len(z)) + z + bytes(s - 8 - len(z)) + d[o + 8 + s:]


def find(d):
    """offsets of all pictures in a file"""
    return [m.start() for m in re.finditer(rb'ADCG|BPV1|PVRT', d)]


def check():
    a = np.arange(64 * 32) % 65536; T = tw(64, 32); assert sorted(T.ravel()) == list(range(2048)) and T[1, 0] == 1 and T[0, 1] == 2
    p = np.arange(65536).reshape(256, 256).astype('<u2')
    for f in (0, 1, 2): assert (pixels(rgba(p, f), f) == p).all(), f
    print('ok')


def scan1(t):
    """all pictures of one container: [(number, format, layout, image)] or the error"""
    d, o = t
    try:
        r = body(d, 0)[0]
        if d[:4] == b'ADCG': return [(0, r[16], r[17], picture(r))]
        return [(i, f, k, texture(r, a, f, k, w, h)) for i, a, f, k, w, h in (pvrt(r) if d[:4] == b'PVRT' else textures(r)) if 0 < w <= 1024 and 0 < h <= 1024]
    except Exception as e: return type(e).__name__


if __name__ == '__main__':
    if len(sys.argv) < 2: check(); sys.exit()
    import collections, hashlib, multiprocessing, ex
    from gdi import Gdi
    disc, out, only = sys.argv[2:5]; small = 'small' in sys.argv; g = Gdi(ex.disc(disc)); bad = collections.Counter(); seen = set(); os.makedirs(out, exist_ok=True)
    old = Gdi(ex.disc('s3d1')) if disc != 's3d1' else None             # other discs: only what differs from disc 1
    with multiprocessing.Pool(5) as P, open(out + '/list.tsv', 'w') as L:
        for fn in sorted(g.files):
            if not re.search(only, fn): continue
            d = g.read(fn)
            if old and fn in old.files and old.files[fn][1:] == g.files[fn][1:] and old.read(fn) == d: continue
            F = find(d)
            for o, R in zip(F, P.imap(scan1, ((d[o:o + struct.unpack_from('<I', d, o + 4)[0] + 64], o) for o in F), 4)):
                if isinstance(R, str): bad[fn.split('/')[-1], R] += 1; continue
                for i, f, k, im in R:
                    if im is None: bad[fn.split('/')[-1], 'layout %d' % k] += 1; continue
                    key = hashlib.md5(im.tobytes()).digest()
                    if key in seen: continue
                    seen.add(key); n = '%s_%x_%d.png' % (fn.replace('/', '-'), o, i); I = Image.fromarray(im)
                    if small: I = I.reduce(2)
                    I.save(out + '/' + n, compress_level=1); L.write('%s\t%s\t%x\t%d\t%d\t%d\t%dx%d\n' % (n, fn, o, i, f, k, im.shape[1], im.shape[0]))
    print(len(seen), 'pictures;', dict(bad.most_common(25)))
