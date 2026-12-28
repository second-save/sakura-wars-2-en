"""Compression of Sakura 2 (*.CMP, many *.ALL members). Header: '\\0S8C' or '\\1S8B' + u32be size, or one u32be 0x80000000 + (kind << 24) + size.
Then flag bytes (MSB first, 1 = literal); a pair is u16be: (length-3) in the top bits, distance below. S8C/0x80: 4+12 bits, S8B/0x81: 5+11, S8A/0x82: 6+10, S89/0x83: 7+9.
Small files have three more groups (g = high digit of the first byte, or of a short header 0x80 + (g << 4) + kind), all read by small(): 1 = 's8x' bytes, pairs of 8 bits;
2 = 's4x' half bytes, pairs of 8 bits; 3 = 'S4x' half bytes, pairs of 12 bits. pack writes them as S8C / 0x80, which the game accepts everywhere.
Distances may reach before the start (zeros). s8c.py FILE.. checks that every file survives unpack -> pack -> unpack."""
import struct, sys
MAGIC = {b'\0S8C': 0, b'\1S8B': 1, b'\2S8A': 2, b'\3S89': 3}


def head(d):
    """(kind, size, header length) or None"""
    if d[:4] in MAGIC:
        return MAGIC[d[:4]], struct.unpack_from('>I', d, 4)[0], 8
    if 0x80 <= d[0] <= 0x83:
        return d[0] - 0x80, struct.unpack_from('>I', d)[0] & 0xffffff, 4


def small(d):
    """groups 1-3 -> content, or None: stream of half bytes, high one first; 8 flags, then a unit or a pair (length - minimum, distance in units)"""
    g, kind = d[0] >> 4 & 3, d[0] & 15
    if d[1:3] in (b's8', b's4', b'S4') and d[0] >> 4 in (1, 2, 3): n, i = struct.unpack_from('>I', d, 4)[0], 16
    elif d[0] >> 4 in (9, 10, 11) and kind < 4: n, i = struct.unpack_from('>I', d)[0] & 0xffffff, 8
    else: return None
    x = [y for b in d for y in (b >> 4, b & 15)] + [0] * 8; unit, pair, low, least = ((2, 2, 6, 3), (1, 2, 6, 2), (1, 3, 8, 4))[g - 1]; low -= kind; o = [0] * 4096; end = 4096 + n * 2 // unit

    def get(k):
        nonlocal i
        v = 0
        for _ in range(k): v = v << 4 | x[i]; i += 1
        return v
    while len(o) < end:
        f = get(2)
        for b in range(7, -1, -1):
            if len(o) >= end: break
            if f >> b & 1: o.append(get(unit))
            else:
                v = get(pair); s = len(o) - (v & (1 << low) - 1)
                for k in range((v >> low) + least): o.append(o[s + k])
    o = o[4096:end]; return bytes(o) if unit == 2 else bytes(a << 4 | b for a, b in zip(o[::2], o[1::2]))


def unpack(d, used=False):
    """used: also the packed length"""
    if not used and not head(d): return small(d)
    k, n, i = head(d); B = 12 - k; o = bytearray(4096); end = 4096 + n
    while len(o) < end:
        f = d[i]; i += 1
        for b in range(7, -1, -1):
            if len(o) >= end:
                break
            if f >> b & 1:
                o.append(d[i]); i += 1
            else:
                v = d[i] << 8 | d[i + 1]; i += 2; s = len(o) - (v & (1 << B) - 1)
                for k in range((v >> B) + 3):
                    o.append(o[s + k])
    return (bytes(o[4096:end]), i) if used else bytes(o[4096:end])


def pack(d, like):
    """Compress d with the header form and bit split of the file `like`"""
    if not head(like): like = b'\0S8C'
    kind, _, h = head(like + b'\0' * 4 * (len(like) == 4)); B = 12 - kind; L = (1 << 4 + kind) + 2
    d = bytes(d); n = len(d); out = bytearray(like[:4] + struct.pack('>I', n) if h == 8 else struct.pack('>I', like[0] << 24 | n)); last = {}; i = 0
    while i < n:
        at = len(out); out.append(0)
        for b in range(7, -1, -1):
            if i >= n:
                break
            best = src = 0; m = min(L, n - i)
            for j in reversed(last.get(d[i:i + 3], ())[-48:]):
                if i - j >= 1 << B:
                    break
                l = 3
                while l < m and d[j + l] == d[i + l]:
                    l += 1
                if l > best:
                    best, src = l, j
                    if l == m:
                        break
            if best >= 3:
                out += struct.pack('>H', best - 3 << B | i - src)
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
        if not head(d):
            print(f, 'other format', d[:4]); continue
        u = unpack(d); p = pack(u, d); assert unpack(p) == u, f; a += len(d); b += len(p)
    print('ok: original %d, repacked %d bytes' % (a, b))
