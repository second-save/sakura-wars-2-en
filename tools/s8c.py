"""'\\0S8C' compression (Sakura 2 *.CMP): magic, u32be size, then flag bytes (MSB first, 1 = literal); a pair is u8 (length-3)<<4 | distance>>8, u8 distance.
Distances may reach before the start (zeros). s8c.py FILE.. checks that every file survives unpack -> pack -> unpack."""
import struct, sys
MAGIC = b'\0S8C'


def unpack(d):
    assert d[:4] == MAGIC
    n = struct.unpack_from('>I', d, 4)[0]; o = bytearray(4096); end = 4096 + n; i = 8
    while len(o) < end:
        f = d[i]; i += 1
        for b in range(7, -1, -1):
            if len(o) >= end:
                break
            if f >> b & 1:
                o.append(d[i]); i += 1
            else:
                a, e = d[i], d[i + 1]; i += 2; s = len(o) - ((a & 15) << 8 | e)
                for k in range((a >> 4) + 3):
                    o.append(o[s + k])
    return bytes(o[4096:end])


def pack(d):
    d = bytes(d); n = len(d); out = bytearray(MAGIC + struct.pack('>I', n)); last = {}; i = 0
    while i < n:
        at = len(out); out.append(0)
        for b in range(7, -1, -1):
            if i >= n:
                break
            best = src = 0; m = min(18, n - i)
            for j in reversed(last.get(d[i:i + 3], ())[-48:]):
                if i - j > 4095:
                    break
                l = 3
                while l < m and d[j + l] == d[i + l]:
                    l += 1
                if l > best:
                    best, src = l, j
                    if l == m:
                        break
            if best >= 3:
                out += bytes(((best - 3) << 4 | (i - src) >> 8, i - src & 255))
            else:
                best = 1; out[at] |= 1 << b; out.append(d[i])
            for k in range(i, i + best):
                last.setdefault(d[k:k + 3], []).append(k)
            i += best
    return bytes(out)


if __name__ == '__main__':
    a = b = 0
    for f in sys.argv[1:]:
        d = open(f, 'rb').read()
        if d[:4] != MAGIC:
            print(f, 'not S8C', d[:4]); continue
        u = unpack(d); p = pack(u); assert unpack(p) == u, f; a += len(d); b += len(p)
    print('ok: original %d, repacked %d bytes' % (a, b))
