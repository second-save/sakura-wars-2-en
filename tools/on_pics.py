"""Online games: pictures of a file, whatever the container (PVM/PVR/BIN with PVRT; PAK0 with packed models; chunk files .CSD .CSX .CNK .BP1 .BPX .CBX with texture sets "BPV1").
P = Pics(name, data); P.S = {key: RGBA array}; change arrays; P.done() -> new file (only changed pictures are encoded again).  CLI: on_pics.py FILE.. -> work/onp/FILE-KEY.png"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import og_adc, on_prs as prs


def chunks(d):
    p = 0; o = []
    while p + 8 <= len(d):
        if not d[p:p + 4].strip(b'\0'): p += 4; continue
        s, = struct.unpack_from('<I', d, p + 4); o.append((d[p:p + 4], p, s)); p += 8 + s
    return o


def size(k, w, h): return {3: 2048 + w * h // 4, 4: 2048 + (w * h - 1) // 3 + 2, 16: None, 1: w * h * 2, 9: w * h * 2, 13: w * h * 2, 5: w * h // 2, 7: w * h}.get(k)


class Pics:
    def __init__(s, name, d):
        s.name, s.d, s.B, s.S = name, bytes(d), {}, {}
        if d[:4] == b'PAK0': s._pak('', s.d)
        elif os.path.splitext(name)[1] in ('.CSD', '.CSX', '.CNK', '.BP1', '.BPX', '.CBX'):
            C = chunks(s.d)
            for i, (t, p, z) in enumerate(C):
                if t == b'BPV1':
                    packed = i + 1 < len(C) and C[i + 1][0] == b'CPRS'; x = prs.unpack(s.d[p + 16:p + 8 + z]) if packed else s.d[p + 8:p + 8 + z]; s.B[str(i)] = 'set', packed, x; s._set(str(i), x)
        else: s.B[''] = 'raw', False, s.d; s._raw('', s.d)
        s.old = {k: a.copy() for k, a in s.S.items()}

    def _raw(s, b, x):
        for n, (o, a) in enumerate(og_adc.sheets(x)): s.S['%s#%d' % (b, n)] = a

    def _pak(s, pre, d):
        for i, (a, r, x) in enumerate(prs.entries(d)):
            if not r: continue
            k = pre + '%d' % i; e = x if x else d[a:a + r]
            if e[:4] == b'PAK0': s._pak(k + '.', e)
            elif b'PVRT' in e: s.B[k] = 'raw', x is not None, e; s._raw(k, e)

    def _set(s, b, x):
        for n, (e, o, f, k, w, h, z) in enumerate(table(x)):
            v = pvrt(x, o, f, k, w, h, z)
            try: s.S['%s#%d' % (b, n)] = og_adc.tex(v, 0)
            except Exception as q: print(s.name, b, n, 'format', f, k, w, h, repr(q))

    def done(s):
        new = {}
        for b, (kind, packed, x) in s.B.items():
            C = [(int(k.split('#')[1]), a) for k, a in s.S.items() if k.split('#')[0] == b and not np.array_equal(a, s.old[k])]
            if not C: continue
            y = bytearray(x); T = og_adc.sheets(x) if kind == 'raw' else table(x)
            for n, a in C:
                if kind == 'raw': og_adc.encode(y, T[n][0], a)
                else: e, o, f, k, w, h, z = T[n]; v = bytearray(pvrt(x, o, f, k, w, h, z)); og_adc.encode(v, 0, a); y[o:o + z] = v[16:16 + z]
            assert len(y) == len(x); new[b] = bytes(y)
        if '' in new: return new['']
        if s.d[:4] == b'PAK0': return s._repak('', s.d, new)
        o = bytearray(); C = chunks(s.d); at = 0
        for i, (t, p, z) in enumerate(C):
            if str(i) in new:
                x = new[str(i)]; q = prs.pack(x) if s.B[str(i)][1] else None; body = struct.pack('<2I', len(x), len(q)) + q if q is not None else x; body += bytes(-len(body) % 4); o += s.d[at:p] + t + struct.pack('<I', len(body)) + body; at = p + 8 + z
        return bytes(o + s.d[at:])

    def _repak(s, pre, d, new):
        d = bytearray(d)
        for i, (a, r, x) in enumerate(prs.entries(bytes(d))):
            k = pre + '%d' % i
            if k in new:
                if x: prs.put(d, a, r, new[k])
                else: d[a:a + r] = new[k]
            elif any(n.startswith(k + '.') for n in new): d[a:a + r] = s._repak(k + '.', bytes(d[a:a + r]), new)
        return bytes(d)


def table(x):
    """(entry, data place, colour format, data format, width, height, size) of the textures of a set"""
    t, n = struct.unpack_from('<2I', x); E = [struct.unpack_from('<I', x, t + 12 * i)[0] for i in range(n)]; D = [struct.unpack_from('<I', x, e)[0] for e in E]; stop = sorted(set(D)) + [len(x)]; o = []
    for e, p in zip(E, D):
        k, f = x[e + 6], x[e + 7]; w, h = struct.unpack_from('<2I', x, e + 16); k, f = (x[e + 7], x[e + 6]); o.append((e, p, f, k, w, h, next(q for q in stop if q > p) - p))
    return o


def pvrt(x, o, f, k, w, h, z): return b'PVRT' + struct.pack('<I4B2H', z + 8, f, k, 0, 0, w, h) + x[o:o + z]


if __name__ == '__main__':
    import ex; from gdi import Gdi; from PIL import Image
    g = Gdi(ex.disc('ont'))
    for f in sys.argv[1:]:
        P = Pics(f, g.read(f)); assert P.done() == P.d, f
        for k, a in P.S.items(): Image.fromarray(a).save('work/onp/%s-%s.png' % (f.split('.')[0], k.strip('#').replace('#', '_')))
        print(f, {k: a.shape[:2] for k, a in P.S.items()})
