"""4-bit twiddled PVR atlases inside the battle programs' M??VDP1.CMP (packed files in the packed file).
sw2_atlas.py FILE.CMP  -> sheets work/atlas/FILE_place.png"""
import os, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c


def order(n):
    """nibble number of every pixel of an n x n square: y in the even bits, x in the odd ones, low nibble first"""
    y, x = np.mgrid[:n, :n]; m = np.zeros((n, n), int)
    for b in range(n.bit_length() - 1): m |= ((y >> b & 1) << (2 * b)) | ((x >> b & 1) << (2 * b + 1))
    return m


def read(d):
    """PVRT, 4 bits -> h x w pixels"""
    assert d[:4] == b'PVRT' and d[9] == 5, d[:16].hex(); w, h = struct.unpack_from('<2H', d, 12); n = min(w, h)
    a = np.frombuffer(d[16:16 + w * h // 2], np.uint8); a = np.stack([a & 15, a >> 4], 1).reshape(-1, n * n)[:, order(n)]
    return np.concatenate(a, 1 if w > h else 0)


def write(d, p):
    """d with its pixels replaced"""
    h, w = p.shape; n = min(w, h); out = np.zeros((max(w, h) // n, n * n), np.uint8); out[:, order(n)] = p.reshape(-1, n, n) if h > w else p.reshape(n, -1, n).transpose(1, 0, 2)
    out = out.reshape(-1, 2); return d[:16] + (out[:, 0] | out[:, 1] << 4).astype(np.uint8).tobytes() + d[16 + w * h // 2:]


def members(d):
    """[(place, packed length, unpacked)] of the packed atlases in d"""
    out = []
    for i in range(0, len(d) - 64, 256):
        if d[i:i + 16].strip(b'\0') and s8c.head(d[i:i + 64]):
            try: u, n = s8c.unpack(d[i:i + (1 << 20)], True)
            except (IndexError, ValueError, AssertionError, TypeError): continue
            if u[:4] == b'PVRT' and u[9] == 5: out.append((i, n, u))
    return out


if __name__ == '__main__':
    import sw2_tab as T
    os.makedirs('work/atlas', exist_ok=True)
    for f in sys.argv[1:]:
        for i, n, u in members(T.load(f)):
            p = read(u); assert write(u, p) == u; q = 'work/atlas/%s_%x.png' % (f.split('.')[0], i); Image.fromarray((p * 17).astype(np.uint8)).save(q); print(q, p.shape, hex(n))
