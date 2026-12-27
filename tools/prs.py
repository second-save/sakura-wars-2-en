"""Sega PRS compression and the PAK0 archives of the online games (sectors: "PAK0", count, offsets; entries "PMDL", stored size - 8, unpacked size, stream size, stream)."""
import struct


def unpack(s):
    o = bytearray(); p = 0; f = n = 0

    def bit():
        nonlocal f, n, p
        if not n: f = s[p]; p += 1; n = 8
        b = f & 1; f >>= 1; n -= 1; return b
    while True:
        if bit(): o.append(s[p]); p += 1; continue
        if bit():
            w = s[p] | s[p + 1] << 8; p += 2
            if not w: return bytes(o)
            d = (w >> 3) - 0x2000; k = w & 7
            if k: k += 2
            else: k = s[p] + 1; p += 1
        else:
            k = bit() << 1; k = (k | bit()) + 2; d = s[p] - 256; p += 1
        for _ in range(k): o.append(o[d])


def pack(b):
    """cheapest way through the data: literal 9 bits, copy of 2-5 from at most 256 back 12, copy of 3-9 from at most 8191 back 18, of 10-256 26"""
    b = bytes(b); N = len(b); H = {}; far = [(0, 0)] * N; near = [(0, 0)] * N; skip = 0
    for i in range(N - 1):
        k2 = b[i:i + 2]; j = b.rfind(k2, max(0, i - 256), i + 1)
        if j >= 0:
            best = 0, 0; tries = 0
            while j >= 0 and tries < 12:
                k = 2
                while k < 5 and i + k < N and b[j + k] == b[i + k]: k += 1
                if k > best[0]: best = k, j - i
                if k == 5: break
                j = b.rfind(k2, max(0, i - 256), j + 1); tries += 1
            near[i] = best
        L = H.setdefault(b[i:i + 3], [])
        if i >= skip:
            best = 0, 0
            for j in reversed(L[-100:]):
                if i - j > 0x1fff: break
                if best[0] and (i + best[0] >= N or b[j + best[0]] != b[i + best[0]]): continue
                k = 3
                while k < 256 and i + k < N and b[j + k] == b[i + k]: k += 1
                if k > best[0]: best = k, j - i
                if k == 256: break
            far[i] = best if i + 3 <= N else (0, 0)
            if best[0] >= 64: skip = i + best[0] - 2            # inside a long copy nothing is searched
        elif far[i - 1][0] > 3: far[i] = far[i - 1][0] - 1, far[i - 1][1]
        L.append(i)
    cost = [0] * (N + 1); how = [None] * N
    for i in range(N - 1, -1, -1):
        c, h = cost[i + 1] + 9, None
        k, d = near[i]
        for n in range(2, k + 1):
            if cost[i + n] + 12 < c: c, h = cost[i + n] + 12, (n, d, 1)
        k, d = far[i]
        for n in range(3, min(k, 9) + 1):
            if cost[i + n] + 18 < c: c, h = cost[i + n] + 18, (n, d, 0)
        for n in (range(10, k + 1) if k < 32 else range(k - 8, k + 1)):
            if cost[i + n] + 26 < c: c, h = cost[i + n] + 26, (n, d, 0)
        cost[i], how[i] = c, h
    o = bytearray(1); F = [0, 0]                 # place of the flag byte, bits used

    def bit(x):
        if F[1] == 8: F[0] = len(o); o.append(0); F[1] = 0
        o[F[0]] |= x << F[1]; F[1] += 1
    i = 0
    while i < N:
        if how[i] is None: bit(1); o.append(b[i]); i += 1; continue
        k, d, short = how[i]; bit(0)
        if short: bit(0); bit(k - 2 >> 1); bit(k - 2 & 1); o.append(d & 255)
        else:
            bit(1); o += struct.pack('<H', (d + 0x2000) << 3 | (k - 2 if k < 10 else 0))
            if k >= 10: o.append(k - 1)
        i += k
    bit(0); bit(1); o += b'\0\0'
    return bytes(o)


def entries(d):
    """[(offset, room, unpacked data or None when it isn't packed)]"""
    n, = struct.unpack_from('<I', d, 4); at = list(struct.unpack_from('<%dI' % n, d, 8)); o = []
    for a, e in zip(at, at[1:] + [len(d)]): o.append((a, e - a, unpack(d[a + 16:]) if d[a:a + 4] == b'PMDL' and struct.unpack_from('<I', d, a + 4)[0] - 12 <= struct.unpack_from('<I', d, a + 12)[0] <= struct.unpack_from('<I', d, a + 4)[0] else None))
    return o


def put(d, a, room, data):
    """writes an entry back into its place (bytearray)"""
    s = pack(data); assert len(s) + 16 <= room, 'entry %x: %d bytes, room %d' % (a, len(s) + 16, room)
    d[a:a + room] = (b'PMDL' + struct.pack('<3I', len(s) + 8, len(data), len(s)) + s).ljust(room, b'\0')


if __name__ == '__main__':
    import ex; from gdi import Gdi
    g = Gdi(ex.disc('ont'))
    for f in sorted(g.files):
        if not f.endswith('.PAK'): continue
        d = g.read(f)
        if d[:4] != b'PAK0': print(f, d[:4]); continue
        E = entries(d); print(f, [(hex(a), r, len(x) if x else d[a:a + 4], struct.unpack_from('<3I', d, a + 4) if x else 0, x.count(b'PVRT') if x else 0) for a, r, x in E][:6])
        for a, r, x in E[:1]:
            if x and r < 60000: s = pack(x); assert unpack(s) == x; print('   repacked %d, was %d' % (len(s), struct.unpack_from('<I', d, a + 12)[0]))
