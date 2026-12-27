"""Full screens of Sakura 2: 32x32 twiddled tiles, 16-bit colour, 20 to a row, sometimes with a 0x60 header.
sw2_bg.py            contact sheets of every such picture -> work/bg/n.png, list -> work/bg/list.txt"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sw2_idx
_y, _x = np.mgrid[:32, :32]; M = np.zeros((32, 32), int)
for _b in range(5): M |= ((_y >> _b & 1) << (2 * _b)) | ((_x >> _b & 1) << (2 * _b + 1))


def tiles(d, head=0):
    """n x 32 x 32 colours"""
    a = np.frombuffer(d[head:], '<u2'); return a[:len(a) // 1024 * 1024].reshape(-1, 1024)[:, M]


def untile(t):
    """tiles back to bytes"""
    out = np.zeros((len(t), 1024), '<u2'); out[:, M] = t; return out.tobytes()


def screen(t, w=20):
    n = len(t) // w * w; return t[:n].reshape(-1, w, 32, 32).transpose(0, 2, 1, 3).reshape(-1, w * 32)


def cells(s):
    h, w = s.shape; return s.reshape(h // 32, 32, w // 32, 32).transpose(0, 2, 1, 3).reshape(-1, 32, 32)


def pvr(d):
    """battle loading screen: 565 colours, 480 x 640, from its PVR textures side by side; and [(data offset, w, h)]"""
    o, P = 0, []
    while (o := d.find(b'PVRT', o)) >= 0:
        w, h = struct.unpack_from('<2H', d, o + 12); assert d[o + 8:o + 10] == b'\1\x09'; P.append((o + 16, w, h)); o += 16 + w * h * 2
    return np.concatenate([np.frombuffer(d[o:o + w * h * 2], '<u2').reshape(h, w) for o, w, h in P], 1), P


def unpvr(d, s, P):
    d, x = bytearray(d), 0
    for o, w, h in P:
        d[o:o + w * h * 2] = s[:, x:x + w].astype('<u2').tobytes(); x += w
    return bytes(d)


def rgb1555(v): v = v.astype(int); return np.stack([(v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v & 31) * 255 // 31], -1).astype(np.uint8)
def rgb565(v): v = v.astype(int); return np.stack([(v >> 11 & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31], -1).astype(np.uint8)


if __name__ == '__main__':
    os.makedirs('work/bg', exist_ok=True); t = tiles(os.urandom(8192)); assert (tiles(untile(t)) == t).all()
    L = [(n, o, b) for n, o, p, b in sw2_idx.blobs() if len(b) in (0xa0000, 0xa0060, 0x96000, 0x96060, 0xa8000)]; seen = set(); T = []
    for n, o, b in L:
        if hash(b) in seen: continue
        seen.add(hash(b)); T.append((n, o, b))
    with open('work/bg/list.txt', 'w') as f:
        for k in range(0, len(T), 42):
            im = Image.new('RGB', (1540, 1120)); D = ImageDraw.Draw(im)
            for j, (n, o, b) in enumerate(T[k:k + 42]):
                x, y = j % 7 * 220, j // 7 * 186; s = Image.fromarray(rgb565(pvr(b)[0]) if b[:4] == b'GBIX' else rgb1555(screen(tiles(b)[1:]))).resize((216, 172)); im.paste(s, (x, y + 11))
                D.text((x, y), '%d %s %s' % (k + j, os.path.basename(n), '' if o is None else hex(o)), fill=(255, 255, 0)); print(k + j, n, o and hex(o), file=f)
            im.save('work/bg/%d.png' % (k // 42))
    print(len(T))
