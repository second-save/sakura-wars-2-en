"""Staff roll of Sakura 2 (SAKURA3/EDSTF.ALL): 20 maps of 0x800 bytes (rows of 10 cells, big-endian, cell x 2; 51 rows), then 5 packed sets of 32x32 grey cells. text/sw2/staff.tsv
roll(d) -> (English maps, {place: unpacked cells}).   cards() = the title cards before it.   sw2_staff.py -> work/staff.png"""
import os, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c, sw1_gfx as G, sw2_bg as B
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS = {0xa000: (0, 1, 2, 3), 0x20000: (4, 5, 6), 0x29800: (7, 18, 8, 9, 10, 11), 0x4a000: (12, 13), 0x52800: (14, 15, 16, 17)}        # which maps use which cells


def text():
    P = {}
    for l in open(ROOT + '/text/sw2/staff.tsv', encoding='utf-8').read().splitlines():
        if l[:1] == '@': p = P.setdefault(int(l[1:]), [])
        elif l and l[0] != '#': p.append(l)
    return P


def page(d, p, c):
    m = np.frombuffer(d, '>u4', 510, p * 0x800) // 2; return c[m].reshape(51, 10, 32, 32).transpose(0, 2, 1, 3).reshape(1632, 320).copy()


def lines(a):
    """[(y, height, x, brightest)] of the lines; a label touching the name under it is cut off after 20 rows"""
    r, out, y = a.max(1) > 40, [], 0
    while y < len(r):
        if not r[y]: y += 1; continue
        e = y + int(np.argmin(r[y:]))
        for s, t in ((y, y + 20), (y + 20, e)) if 45 < e - y < 55 else ((y, e),): z = a[s:t]; out.append((s, t - s, int(np.nonzero((z > 40).any(0))[0][0]), int(z.max())))
        y = e
    return out


def english(a, T, p):
    L = lines(a); new = np.zeros_like(a); assert len(L) == len(T), (p, len(L), len(T))
    for (y, h, x, top), t in zip(L, T):
        if t == '-': new[y:y + h] = a[y:y + h]; continue
        size = 27 if top > 240 else 17 if top > 215 else 22; im = Image.new('RGBA', (320, 40), (0, 0, 0, 255)); x = min(x, 24) if top > 240 else x
        G.text(im, (x, 0, 318, 40), t, (top,) * 3, font=G.R if top > 240 else G.C, align='l', maxs=size, hard=False)
        b = np.array(im.convert('L')); r = np.nonzero(b.any(1))[0]; mid = y + h // 2 - 20
        mid = min(range(max(mid - 4, -int(r[0])), mid + 5), key=lambda k: ((k + int(r[0])) // 32 != (k + int(r[-1])) // 32, abs(k - mid)))        # inside one row of cells when 4 pixels are enough
        y0 = max(0, mid); new[y0:mid + 40] = np.maximum(new[y0:mid + 40], b[y0 - mid:])
    return new


def roll(d):
    out, N, P = bytearray(d), {}, text()
    for o, pages in SETS.items():
        c = np.frombuffer(s8c.unpack(d[o:]), np.uint8).reshape(-1, 32, 32); new = [c[0], c[1] * 0]; at = {new[1].tobytes(): 1}
        assert not c[1].any()
        for p in pages:
            a = page(d, p, c); a = english(a, P[p], p) if p in P else a; m = []
            for q in a.reshape(51, 32, 10, 32).transpose(0, 2, 1, 3).reshape(510, 32, 32):
                k = q.tobytes()
                if k not in at: at[k] = len(new); new.append(q)
                m.append(at[k] * 2)
            old = struct.unpack_from('>510I', d, p * 0x800); struct.pack_into('>510I', out, p * 0x800, *[0 if v == 0 and n == 2 else n for v, n in zip(old, m)])
        print(hex(o), len(c), '->', len(new)); assert len(new) <= 697     # the biggest set of the original
        N[o] = np.concatenate([np.array(new), np.zeros((max(0, len(c) - len(new)), 32, 32), np.uint8)]).tobytes()
    return bytes(out), N



CARDS = 'Executive Producer\nShoichiro Irimajiri', 'General Producer\nOji Hiroi', 'Original Character Design\nKosuke Fujishima', 'Music Composed and Directed by\nKohei Tanaka', 'Story and Screenplay\nSatoru Akahori'


LAST = {0x147800: ((508, 330, 636, 446), 'The End', 34), 0x14b800: ((180, 190, 580, 260), 'And then...', 46)}       # after the roll: place on the 640 x 448 screen of what is replaced


def last(d):
    """two black pictures of EDDATA.ALL: one tile, then 10 x 14 tiles shown twice as wide; colours 0x8000 + grey * 0x421"""
    N = {}
    for o, (box, t, size) in LAST.items():
        T = B.tiles(s8c.unpack(d[o:])).copy(); a = B.screen(T[1:141], 10); x0, y0, x1, y1 = box; im = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 255))
        G.text(im, (0, 0, x1 - x0, y1 - y0), t, (255,) * 3, font=G.S, align='l', size=size, hard=False)
        g = np.array(im.convert('L').resize(((x1 - x0) // 2, y1 - y0), Image.BOX)).astype(int) >> 3; a[y0:y1, x0 // 2:x1 // 2] = np.where(g, 0x8000 | g * 0x421, 0); T[1:141] = B.cells(a); N[o] = B.untile(T)
    return N


def cards():
    """first five members of EDDATA.ALL, shown before the roll: 256 x 96 greys, 1 = black -> {place: picture}"""
    N = {}
    for i, t in enumerate(CARDS):
        im = Image.new('L', (256, 96), 1).convert('RGBA'); a, b = t.split('\n')
        G.text(im, (10, 16, 254, 46), a, (227,) * 3, font=G.C, align='l', maxs=23, hard=False); G.text(im, (40, 48, 254, 80), b, (206,) * 3, align='l', maxs=26, hard=False); N[i * 0x1000] = np.maximum(np.array(im.convert('L')), 1).tobytes()
    return N

if __name__ == '__main__':
    for i, u in enumerate(last(open(ROOT + '/work/s2d3/SAKURA3/EDDATA.ALL', 'rb').read()).values()): Image.fromarray(((B.screen(B.tiles(u)[1:141], 10) & 31) * 8).astype(np.uint8)).resize((640, 448)).save(ROOT + '/work/last%d.png' % i)
    d = open(ROOT + '/work/s2d3/SAKURA3/EDSTF.ALL', 'rb').read(); m, N = roll(d); sh = Image.new('L', (325 * 10, 2080))
    k = 0
    for o, pages in SETS.items():
        c = np.frombuffer(N[o], np.uint8).reshape(-1, 32, 32)
        for p in pages: sh.paste(Image.fromarray(page(m, p, c)[:1035]), (k % 10 * 325, k // 10 * 1040)); k += 1
    for i, u in enumerate(cards().values()): sh.paste(Image.fromarray(np.frombuffer(u, np.uint8).reshape(96, 256)), (i * 260, 1984))
    sh.save(ROOT + '/work/staff.png')
