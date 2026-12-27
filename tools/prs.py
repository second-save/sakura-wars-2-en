"""Sega PRS compression: unpack(data, size), pack(data). `prs.py` = self-check."""


def unpack(b, size=None):
    o = bytearray(); p = 0; bits = n = 0

    def bit():
        nonlocal p, bits, n
        if not n: bits = b[p]; p += 1; n = 8
        x = bits & 1; bits >>= 1; n -= 1; return x
    while size is None or len(o) < size:
        if bit(): o.append(b[p]); p += 1; continue
        if bit():
            w = b[p] | b[p + 1] << 8; p += 2
            if not w: break
            d = (w >> 3) - 0x2000; k = w & 7
            if k: k += 2
            else: k = b[p] + 1; p += 1
        else:
            k = bit() << 1; k = (k | bit()) + 2; d = b[p] - 0x100; p += 1
        if len(o) + d < 0: raise ValueError('not PRS')
        for _ in range(k): o.append(o[d])
    return bytes(o)


def pack(d):
    o = bytearray(); at = -1; n = 8

    def bit(x):
        nonlocal at, n
        if n == 8: at = len(o); o.append(0); n = 0
        o[at] |= x << n; n += 1
    H = {}; i = 0; L = len(d)

    def find(i):
        best = (0, 0)
        for j in reversed(H.get(d[i:i + 2], ())):
            if i - j > 0x1fff: break
            k = 2
            while k < 256 and i + k < L and d[j + k] == d[i + k]: k += 1
            if k > best[0] and (k > 2 or i - j <= 256): best = (k, i - j)
            if k == 256: break
        return best

    def add(i): H.setdefault(d[i:i + 2], []).append(i) if len(H.get(d[i:i + 2], ())) < 4096 else H.__setitem__(d[i:i + 2], H[d[i:i + 2]][2048:] + [i])
    while i < L:
        k, s = find(i)
        if k > 2 and i + 1 < L:             # lazy: a longer match one byte later wins
            add(i); k2 = find(i + 1)[0]; H[d[i:i + 2]].pop()
            if k2 > k + 1: k = 0
        if k < 2: bit(1); o.append(d[i]); k = 1
        elif k <= 5 and s <= 256: bit(0); bit(0); bit(k - 2 >> 1); bit(k - 2 & 1); o.append(256 - s)
        else:
            w = 0x2000 - s << 3; bit(0); bit(1)
            if k <= 9: w |= k - 2; o += w.to_bytes(2, 'little')
            else: o += w.to_bytes(2, 'little') + bytes([k - 1])
        for j in range(i, i + k): add(j)
        i += k
    bit(0); bit(1); o += b'\0\0'; return bytes(o)


if __name__ == '__main__':
    import os
    for t in (b'a', b'abcabcabcabcabcabcabc' * 40, bytes(range(256)) * 80 + os.urandom(500), bytes(9000)): assert unpack(pack(t)) == t
    print('ok')
