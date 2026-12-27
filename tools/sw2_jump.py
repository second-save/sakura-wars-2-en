"""Test helper: sw2_jump.py STATE bN OUT  copy of a Flycast save state whose saves (all copies of TEMPLATE) resume at battle N (0..20): the game saves before each battle"""
import struct, sys, zlib


TEMPLATE = b'SAKURA_2.001'
# scene of each battle: arguments of script command 0820 (scene, battle)
SCENE = 3, 7, 11, 17, 23, 32, 41, 41, 49, 51, 55, 57, 59, 59, 74, 77, 78, 80, 85, 86, 87


def crc(d, n):
    v = 0
    for i in range(n):
        v ^= (0 if i in (0x46, 0x47) else d[i]) << 8
        for _ in range(8): v = (v << 1 ^ 4129 if v & 0x8000 else v << 1) & 0xffff
    return v


def card(b, n_battle):
    """memory card image with every save = TEMPLATE at that battle"""
    b = bytearray(b); fat, = struct.unpack_from('<H', b, 255 * 512 + 0x46); top, num = struct.unpack_from('<2H', b, 255 * 512 + 0x4a); F = struct.unpack_from('<256H', b, fat * 512); at = {}
    for i in range(num * 16):
        r = b[(top - i // 16) * 512 + i % 16 * 32:][:32]; c, = struct.unpack_from('<H', r, 2); L = []
        while r[0] and c < 256: L.append(c); c = F[c]
        at[bytes(r[4:16])] = L
    d = bytearray(b''.join(b[x * 512:x * 512 + 512] for x in at[TEMPLATE])); n = 0x80 + 512 * struct.unpack_from('<H', d, 0x40)[0] + struct.unpack_from('<I', d, 0x48)[0]
    assert crc(d, n) == struct.unpack_from('<H', d, 0x46)[0] and d[0x6df] == d[0xa16]; d[0x6df] = d[0xa16] = SCENE[n_battle]; struct.pack_into('<H', d, 0xa1a, n_battle); struct.pack_into('<H', d, 0x46, crc(d, n))
    for f in at:
        if f[:10] == b'SAKURA_2.0':
            for i, x in enumerate(at[f]): b[x * 512:x * 512 + 512] = d[i * 512:i * 512 + 512]
    return bytes(b)


if __name__ == '__main__':
    b = open(sys.argv[1], 'rb').read(); p0 = b.index(b'#RZIPv\x01#') + 8; chunk, size = struct.unpack_from('<IQ', b, p0); p = p0 + 12; o = b''
    while len(o) < size: n, = struct.unpack_from('<I', b, p); o += zlib.decompress(b[p + 4:p + 4 + n]); p += 4 + n
    o = bytearray(o); i = -1; hits = 0
    while (i := o.find(b'\x33\0', i + 1)) >= 0:            # the card's directory: entries of 32 bytes, 'SAKURA_2.001' at 4
        if o[i + 4:i + 16] != b'SAKURA_2.001': continue
        for e in range(16):                                 # which entry of the first directory block (253) it is
            s = i - e * 32 - 253 * 512
            if s >= 0 and o[s + 255 * 512:s + 255 * 512 + 16] == b'\x55' * 16: o[s:s + 131072] = card(o[s:s + 131072], int(sys.argv[2][1:])); hits += 1; break
    assert hits, 'no memory card found'; out = b[:p0 + 12]
    for q in range(0, size, chunk): z = zlib.compress(bytes(o[q:q + chunk]), 1); out += struct.pack('<I', len(z)) + z
    open(sys.argv[3], 'wb').write(out + b[p:]); print(sys.argv[2], hits, 'card')
