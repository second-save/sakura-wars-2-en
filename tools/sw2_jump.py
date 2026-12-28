"""Test helper: sw2_jump.py CARD.bin bN|SKeess OUT.bin   copy of a memory card image whose saves (all copies of TEMPLATE) resume at battle N (0..20) or at the start of a scene. Works on all three discs"""
import os, re, struct, sys


MODE, KIND = (int(x) for x in os.environ.get('MODE', '1,0').split(','))
TEMPLATE = b'SAKURA_2.001'
# scene of each battle: arguments of script command 0820 (scene, battle)
SCENE = 3, 7, 11, 17, 23, 32, 41, 41, 49, 51, 55, 57, 59, 59, 74, 77, 78, 80, 85, 86, 87


def crc(d, n):
    v = 0
    for i in range(n):
        v ^= (0 if i in (0x46, 0x47) else d[i]) << 8
        for _ in range(8): v = (v << 1 ^ 4129 if v & 0x8000 else v << 1) & 0xffff
    return v


def card(b, scene, battle):
    """memory card image with every save = TEMPLATE at that scene (battle None: its start)"""
    b = bytearray(b); fat, = struct.unpack_from('<H', b, 255 * 512 + 0x46); top, num = struct.unpack_from('<2H', b, 255 * 512 + 0x4a); F = struct.unpack_from('<256H', b, fat * 512); at = {}
    for i in range(num * 16):
        r = b[(top - i // 16) * 512 + i % 16 * 32:][:32]; c, = struct.unpack_from('<H', r, 2); L = []
        while r[0] and c < 256: L.append(c); c = F[c]
        at[bytes(r[4:16])] = L
    d = bytearray(b''.join(b[x * 512:x * 512 + 512] for x in at[TEMPLATE])); n = 0x80 + 512 * struct.unpack_from('<H', d, 0x40)[0] + struct.unpack_from('<I', d, 0x48)[0]
    assert crc(d, n) == struct.unpack_from('<H', d, 0x46)[0] and d[0x6df] == d[0xa16]; d[0x6df] = d[0xa16] = scene; struct.pack_into('<2H', d, 0xa18, KIND if battle is None else 1, battle or 0); d[0xa14] = MODE if battle is None else 2; struct.pack_into('<H', d, 0x46, crc(d, n))
    for f in at:
        if f[:10] == b'SAKURA_2.0':
            for i, x in enumerate(at[f]): b[x * 512:x * 512 + 512] = d[i * 512:i * 512 + 512]
    return bytes(b)


if __name__ == '__main__':
    src, what, dst = sys.argv[1:]
    if what[0] == 'b': n = int(what[1:]), SCENE[int(what[1:])]
    else:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ex; from gdi import Gdi
        n = None, re.findall(rb'(SK\d{4})\.BIN', Gdi(ex.disc('s2d1')).read('1_SK2.BIN')).index(what.encode())
    open(dst, 'wb').write(card(open(src, 'rb').read(), n[1], n[0])); print(what, 'scene', n[1])
