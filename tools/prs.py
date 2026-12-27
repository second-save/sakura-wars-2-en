"""Sega PRS compression: unpack(data, size), pack(data). `prs.py` = self-check."""
import ctypes, os, subprocess
_C = None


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
    """smallest PRS data (tools/prs.c, compiled into build/ when needed)"""
    global _C
    if _C is None:
        here = os.path.dirname(os.path.abspath(__file__)); so = here + '/../build/prs.so'; os.makedirs(here + '/../build', exist_ok=True)
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(here + '/prs.c'): subprocess.run(['cc', '-O2', '-shared', '-fPIC', '-o', so + str(os.getpid()), here + '/prs.c'], check=True); os.replace(so + str(os.getpid()), so)
        _C = ctypes.CDLL(so).prs_pack
    o = ctypes.create_string_buffer(len(d) * 9 // 8 + 16); n = _C(bytes(d), len(d), o); return o.raw[:n]


if __name__ == '__main__':
    for t in (b'a', b'abcabcabcabcabcabcabc' * 40, bytes(range(256)) * 80 + os.urandom(500), bytes(9000)): assert unpack(pack(t)) == t
    print('ok')
