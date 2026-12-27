"""Cut a file of packed pictures into its pictures by how well rows line up: sw2_cut.py FILE[@member] [--pal FILE.PAL|NAME.state:BANK] [--from HEX --to HEX] -> work/cut/FILE_n.png sheets with offset, size, depth.
shortcut: blank areas and noise are cut at random; exact sizes for a redraw come from sw2_sprites.py when a cut looks wrong"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, 'work')
import sw2_idx
S = [8 * k for k in list(range(1, 33)) + list(range(34, 90, 2))]      # bytes per row


def cut(d):
    """[(offset, bytes per row, rows)]"""
    a = np.frombuffer(d, np.uint8).astype(int); n = len(a) // 8; g = 8
    C = np.full((n + 1, len(S)), 1e9)           # cost of the row at block p, given the one above
    for k, s in enumerate(S):
        if len(a) < 2 * s: continue
        x = np.zeros(len(a) + 1); hi, lo = a >> 4, a & 15
        t = np.abs(a[s:] - a[:-s]); e = np.minimum(np.minimum(t, 8) / 16 + (t > 0) * .5, 1); x[s + 1:] = np.cumsum(e)
        q = np.arange(s // g, n - s // g + 1); C[q, k] = x[q * g + s] - x[q * g]
    step = np.array([s // g for s in S]); K = np.arange(len(S)); B = np.full(n + 1, 1e18); B[0] = 0; F = np.full((n + 1, len(S)), 1e18); R = np.zeros((n + 1, len(S)), int); W = [None] * (n + 1)
    first = np.array(S) * .55 + 14
    for p in range(1, n + 1):
        o = p - step; ok = o >= 0; o = np.where(ok, o, 0)
        c1 = np.where(ok, F[o, K] + C[o, K], 1e18); c2 = np.where(ok, B[o] + first, 1e18)
        c = np.minimum(c1, c2); F[p] = c; R[p] = np.where(c1 <= c2, R[o, K] + 1, 1)
        if p % 4 == 0 or p == n:                # pictures start at multiples of 32 bytes
            k = int(np.argmin(c)); B[p] = c[k]; W[p] = k
    out, p = [], n
    while p > 0:
        k = W[p]; h = R[p][k]; s = S[k]; p -= h * s // g; out.append((p * g, s, h))
    return out[::-1]


def deep(b):
    """8 if the bytes look like 8-bit pixels: neighbours differ in a smooth way as bytes, not as nibbles"""
    a = np.frombuffer(b, np.uint8).astype(int); hi, lo = a >> 4, a & 15
    if len(set(a.tolist())) < 12: return 4
    return 8 if np.abs(np.diff(a)).mean() * .33 < np.abs(hi - lo).mean() + .3 or len(set(a.tolist())) > 150 else 4


def sheet(name, d, pal=None, base=0, depth=None):
    os.makedirs('work/cut', exist_ok=True); x = y = row = n = 0; W, H = 1400, 1500; P = []; im = Image.new('RGB', (W, H), (90, 0, 90)); D = ImageDraw.Draw(im)
    for o, s, h in cut(d):
        b = d[o:o + s * h]; dp = depth or deep(b); a = np.frombuffer(b, np.uint8)
        if not a.any(): continue
        if dp == 4: a = np.stack([a >> 4, a & 15], -1).reshape(-1)
        a = a.reshape(h, -1); q = Image.fromarray(pal[a] if pal is not None and dp == 8 else (a * (17 if dp == 4 else 1)).astype(np.uint8)); w = max(q.width, 96)
        for t in range(0, h, 1400):
            z = q.crop((0, t, q.width, min(h, t + 1400)))
            if x + w > W: x, y, row = 0, y + row + 3, 0
            if y + z.height + 11 > H:
                P.append(im); im = Image.new('RGB', (W, H), (90, 0, 90)); D = ImageDraw.Draw(im); x = y = row = 0
            D.text((x, y), '%x %dx%d/%d' % (base + o, q.width, h, dp), fill=(255, 255, 0)); im.paste(z, (x, y + 11)); x += w + 4; row = max(row, z.height + 11)
    P.append(im.crop((0, 0, W, min(H, y + row + 3))))
    for i, p in enumerate(P): p.save('work/cut/%s_%d.png' % (name, i))
    print(name, len(P), 'sheets')


def palette(spec):
    if not spec: return None
    from sw2_sprites import rgb, CRAM
    if '.state:' in spec:
        import ram
        f, b = spec.split(':'); r, o = ram.load('work/snap/' + f); m = r[o:o + (16 << 20)]; return rgb(np.frombuffer(m, '<u2', 256, CRAM - 0x8c000000 + 2 * int(b, 16)))
    return rgb(np.frombuffer(open(spec, 'rb').read(), '<u2', 256))


if __name__ == '__main__':
    A = sys.argv[1:]; opt = {A[i][2:]: A[i + 1] for i in range(len(A) - 1) if A[i][:2] == '--'}; f = A[0]; pal = palette(opt.get('pal'))
    f, _, m = f.partition('@'); d = open(f, 'rb').read(); u = sw2_idx.member(d, int(m, 16) if m else 0); d = u if u is not None else d
    a, b = int(opt.get('from', '0'), 16), int(opt.get('to', hex(len(d))), 16)
    sheet(os.path.basename(f).split('.')[0] + (m and '_' + m), d[a:b], pal, a, int(opt.get('depth', 0)))
