"""Sakura 2, SAKURA1/OMKMODE.BIN: lists of songs, films and minigames. The game loads a set of 32x32 font cells for a list and draws a title as up to 12 cells side by side.
Each English title is drawn as a strip and cut into cells; cells and tables live in unused kanji of the font sheet (FNT4B).   CLI: a picture of all titles in work/extras.png"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sw2_exe, sw2_text as T
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x8cf80000
ROW = 16                    # row of 32 cells (16 KB in one piece) that holds the tables: no kanji of it is used
TAB = sw2_exe.FONT + 4 + ROW * 0x4000
# list: title pointers, their number, literal of the cell list, its old value, literal of the size (format)
LISTS = {'song': (0x4e28, 62, 0x2300, 0x3c54, 0x2308, '<I', 0x13400), 'film': (0x56a8, 58, 0x105c, 0x3538, 0x1068, '<I', 0x12800), 'game': (0x5890, 21, 0x350, 0x34bc, 0x312, '<H', 0x4200)}


def rows():
    return [l.split('\t') for l in open(ROOT + '/text/sw2/extras.tsv').read().splitlines() if l[0] != '#']


def strip(t):
    w = sum(T.W[c] for c in t); assert w <= 384, (t, w)
    a = np.zeros((32, 400), np.uint8); x = 0
    for c in t:
        T.cell_image(c)                     # loads the letter
        n = min(32, T.W[c]); a[:, x:x + n] = np.maximum(a[:, x:x + n], T.G[c][:, :n]); x += T.W[c]
    return T.SHADE[a[:, :-(-w // 32) * 32]]


def layout(pairs):
    """{cell number: picture}, table bytes, {list: (address of its cell list, cells, [addresses of titles])}"""
    free = [x for x in T.kanji()[::-1] if x[1] // 32 != ROW]; used = {c for _, c in pairs.code.values()}; cells, code, lists, tab = {}, {}, {}, bytearray()
    titles = {}
    for l, n, t in rows(): titles.setdefault(l, []).append(t); assert int(n) == len(titles[l]) - 1
    for l, L in titles.items():
        assert len(L) == LISTS[l][1]; order, at = [], []
        for t in L:
            s = strip(t); ids = []
            for x in range(0, s.shape[1], 32):
                p = s[:, x:x + 32]; k = p.tobytes()
                if k not in code: code[k], cell = free.pop(0); assert cell not in used, 'font is full'; cells[cell] = p
                if code[k] not in order: order.append(code[k])
                ids.append(order.index(code[k]) + 1)
            at.append(TAB + len(tab)); tab += struct.pack('<%dH' % (len(ids) + 1), *ids, 0)
        lists[l] = TAB + len(tab), len(order), at; tab += struct.pack('<%dH' % len(order), *order)
    assert len(tab) <= 0x4000 and lists['game'][1] <= 63       # signed 16-bit size
    return cells, bytes(tab), lists


def font(d, pairs):
    """d: unpacked FNT4B, painted by Pairs"""
    cells, tab, _ = layout(pairs); a = np.frombuffer(bytearray(d), np.uint8)
    s = a[4:].reshape(-1, 512) if (len(a) - 4) % 512 == 0 else a[4:4 + (len(a) - 4) // 512 * 512].reshape(-1, 512)
    for c, v in cells.items():
        y, x = c // 32 * 32, c % 32 * 16; s[y:y + 32, x:x + 16] = v[:, 0::2] << 4 | v[:, 1::2]
    o = TAB - sw2_exe.FONT; a[o:o + len(tab)] = np.frombuffer(tab, np.uint8)
    return a.tobytes()


def program(d, pairs):
    d = bytearray(d)
    for l, (cells, n, at) in layout(pairs)[2].items():
        p, count, lit, old, size, fmt, was = LISTS[l]
        sw2_exe.put(d, lit, BASE + old, cells, '<I'); sw2_exe.put(d, size, was, n * 512, fmt)
        struct.pack_into('<%dI' % count, d, p, *at)
    return bytes(d)


if __name__ == '__main__':
    from PIL import Image
    L = [strip(r[2]) for r in rows()]; s = np.zeros((32 * 36, 400 * 4), np.uint8)
    for i, v in enumerate(L): s[i % 36 * 32:i % 36 * 32 + 32, i // 36 * 400:i // 36 * 400 + v.shape[1]] = np.where(v, 255 - v * 15, 0)
    Image.fromarray(s).save(ROOT + '/work/extras.png')
