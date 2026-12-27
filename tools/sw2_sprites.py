"""Sprites on screen in a save state (snap.sh): sw2_sprites.py NAME [WIDTH] -> work/snap/NAME.png with every picture, its size, palette and place in the files"""
import collections, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, 'work')
import sw2_idx, ram
CMD, VRAM, CRAM = 0x8c35cec4, 0x8c982240, 0x8c980220
BPP = {0: 4, 1: 4, 2: 8, 3: 8, 4: 8, 5: 16}


def rgb(v):
    v = np.asarray(v, int); return np.stack([(v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31], -1).astype(np.uint8)


def sprites(m):
    """[(mode, colour bank, w, h, data)] without repeats"""
    out, seen = [], set()
    for i in range(576):
        c = struct.unpack_from('<16H', m, CMD - 0x8c000000 + 32 * i); ext = struct.unpack_from('<3I', m, 0x8c3616c4 - 0x8c000000 + 12 * i)
        if c[0] & 15 > 3 or c[0] & 0x8000 or not c[5]:
            continue
        w, h = (c[5] & 0x3f00) >> 4, (c[5] & 255) << 1; mode = c[2] >> 3 & 7; o = VRAM - 0x8c000000 + c[4] * 32 + (0x200000 if ext[1] & 4 else 0)
        n = w * h * BPP.get(mode, 8) // 8; k = (c[4], c[5], c[3], mode, ext[1] & 4)
        if k in seen or ext[1] & 0x8000 or not n:
            continue
        seen.add(k); out.append((mode, c[3], w, h, m[o:o + n], c[4]))
    return out


def picture(m, mode, col, w, h, d):
    pal = np.frombuffer(m, '<u2', 2048, CRAM - 0x8c000000)
    a = np.frombuffer(d, np.uint8)
    if BPP.get(mode, 8) == 4:
        a = np.stack([a >> 4, a & 15], -1).reshape(-1); base = col & 0x7f0
        if mode == 1:
            lut = np.frombuffer(m, '<u2', 16, VRAM - 0x8c000000 + (col * 8)); return rgb(lut[a.reshape(h, w)])
    elif mode == 5:
        return rgb(np.frombuffer(d, '<u2').reshape(h, w))
    else:
        base = col & 0x700
    return rgb(pal[(base + a.reshape(h, w).astype(int)) & 2047])


def find(d):
    """places of the picture in the files, by its busiest 48 bytes"""
    k = max(range(0, max(1, len(d) - 48), 16), key=lambda i: len(set(d[i:i + 48]))); s = d[k:k + 48]
    if len(set(s)) < 4:
        return []
    return [(n, o, p, i - k) for n, o, p, b in sw2_idx.blobs_cached if (i := b.find(s)) >= k]


if __name__ == '__main__':
    r, o = ram.load('work/snap/%s.state' % sys.argv[1]); m = r[o:o + (16 << 20)]; sw2_idx.blobs_cached = sw2_idx.blobs()
    T, x, y, row, W = [], 0, 0, 0, 1500
    for s in sprites(m):
        try: im = Image.fromarray(picture(m, *s[:5]))
        except (ValueError, IndexError) as e: print('bad', s[:4], e); continue
        T.append((im, s))
    im = Image.new('RGB', (W, 6000), (90, 0, 90)); D = ImageDraw.Draw(im)
    for n, (p, s) in enumerate(T):
        q = find(s[4]); w = max(p.width, 150)
        if x + w > W: x, y, row = 0, y + row + 4, 0
        D.text((x, y), '%d %dx%d m%d c%x' % (n, s[2], s[3], s[0], s[1]), fill=(255, 255, 0)); im.paste(p, (x, y + 11)); x += w + 4; row = max(row, p.height + 12)
        print(n, '%dx%d' % s[2:4], 'mode', s[0], 'col %x' % s[1], 'char %x' % s[5], [(a, b and hex(b), hex(i)) for a, b, c, i in q[:3]])
    im.crop((0, 0, W, y + row + 4)).save('work/snap/%s.png' % sys.argv[1])
