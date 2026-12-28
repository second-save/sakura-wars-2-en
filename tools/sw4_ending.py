"""Sakura Wars 3 and 4, ending: the poem and the first credits (ADVDATA/NC_ALL1.DAT, picture number 99, places in GR.IDX), and longer lines in the staff roll.
The roll (ADVDATA/ENDING.BIN) keeps each line in a record of 76 bytes, 60 of them text = 30 letters, 1000 records: now longer and fewer, in the same room.
CLI: sw4_ending.py OUT.png = the pictures, by groups as on the screen"""
import re, struct, sys
import numpy as np
from PIL import Image, ImageFont
import sw3_font
from sw3_gfx import K, ROOT, S, disc
from sw3_art_titles import FULL, Z, down, flat, grow, put, shape, soft

DAT, IDX, BIN = 'ADVDATA/NC_ALL1.DAT', 'ADVDATA/GR.IDX', 'ADVDATA/ENDING.BIN'
WHITE, BROWN = (255, 255, 255), (102, 85, 68)
POEM = {0: ("A flower's life", 150, 190), 1: ('is but brief;', 290, 240), 2: ('the days we dream', 120, 190), 3: ('pass by at a run.', 260, 240), 4: ('Ah,', 120, 150), 5: ('how cruel, O time,', 165, 200), 6: ('how merciless!', 250, 250),
        7: ('And yet,', 120, 200), 8: ('within my heart', 185, 250), 9: ('it blooms in glory:', 270, 300), 10: ('O my', 212, 235), 11: ('Flower', 304, 235), 12: ('O my', 212, 235), 13: ('Flower', 304, 235)}
CREDITS = {30: ('Chief Executive Producer', 'Tetsu Kayama'), 31: ('General Producer', 'Oji Hiroi'), 32: ('Original Character Design', 'Kosuke Fujishima'), 33: ('Character Design,|Chief Animation Director', 'Hidenori Matsubara'),
           34: ('Music Composed and|Directed by', 'Kohei Tanaka'), 35: ('Story and Screenplay', 'Satoru Akahori'), 36: ('Screenplay', 'Hiroyuki Kawasaki')}


def letters(t, font, size, x, y): m, base = shape(t, font, size); return put(m, x, y - base / Z)


def picture(n):
    if n in POEM: t, x, y = POEM[n]; return np.asarray(flat(down(letters(t, K, 34, x, y)), BROWN if n in (10, 11) else WHITE))
    role, name = CREDITS[n]; role = role.split('|'); low = n % 2; w = max([ImageFont.truetype(S, 21).getlength(r) for r in role] + [20 + ImageFont.truetype(S, 27).getlength(name)]); x = 28 if low else min(408, 616 - w); y = 408 if low else 134 + 24 * (len(role) - 1)
    im = Image.new('RGBA', FULL, BROWN + (0,))
    for t, z, a, b in [(r, 21, x, y - 34 - 24 * (len(role) - 1 - i)) for i, r in enumerate(role)] + [(name, 27, x + 20, y)]: m = letters(t, S, z, a, b); im.alpha_composite(flat(soft(down(grow(m, 1.5)), 1.4, .9), BROWN)); im.alpha_composite(flat(down(m), WHITE))
    return np.asarray(im)


def pictures(d, idx):
    """into the room of the old ones (one row of sectors), with as many shades as fit; the disc has no room for a longer archive"""
    import prs, sw3_pic, sw4_art_memory as A
    idx = bytearray(idx); w = struct.unpack('<%dI' % (len(idx) // 4), idx[:len(idx) & ~3]); d = bytearray(d); at = {}
    for n in [*POEM, *CREDITS, 63]: at[n] = next(i for i in range(len(w) - 3) if w[i:i + 2] == (99, n) and d[w[i + 2] << 11:][:4] == b'AGR2')
    first, end = min(w[i + 2] for i in at.values()), w[at.pop(63) + 2]; assert max(w[i + 2] for i in at.values()) < end
    old = {n: bytes(d[w[i + 2] << 11:(w[i + 2] << 11) + w[i + 3]]) for n, i in at.items()}
    for shades in (15, 7, 5, 4, 3):
        out, places = b'', {}
        for n, o in old.items():
            im = picture(n).copy(); im[..., 3] = np.round(im[..., 3] / 255 * shades) * 255 // shades; im[im[..., 3] == 0, :3] = im[..., :3].reshape(-1, 3)[0]
            u = A.pack(sw3_pic.body(o, 8)[0], im); z = prs.pack(u); k = len(z) + 8 + 3 & ~3; new = o[:12] + struct.pack('<3I', k, len(u), len(z)) + z + bytes(k - 8 - len(z)) + b'CPRS\0\0\0\0EOFC\0\0\0\0'
            assert o[8:12] == b'ADCG'; places[n] = first + len(out) // 2048, len(new); out += new + bytes(-len(new) % 2048)
        if len(out) // 2048 <= end - first: break
    else: raise ValueError('no room: %d sectors, %d there' % (len(out) // 2048, end - first))
    for n, p in places.items(): struct.pack_into('<2I', idx, 4 * at[n] + 8, *p)
    d[first << 11:end << 11] = out + bytes((end - first << 11) - len(out)); print('ending pictures: shades', shades, 'sectors', len(out) // 2048, 'of', end - first); return bytes(d), bytes(idx)


# code of the class that owns the records, 60-frames constant inside it, constants changed, their number, place of the 1000, records now
ROLL = {'sw4': ((0xcc40, 0xea00), 0xd7da, {60: 108, 64: 112, 68: 116, 72: 120, 76: 124}, (1, 62, 8, 5, 42), 0xcd98, 600),
        'sw3': ((0xca00, 0xe700), None, {60: 76, 64: 80, 68: 84, 72: 88, 76: 92}, (1, 62, 8, 5, 42), 0xcb4c, 820)}         # up to 650 lines of at most 36 letters


def module(d, game='sw4'):
    (a, e), skip, new, count, at, records = ROLL[game]; d = bytearray(d); used = dict.fromkeys(new, 0)
    for o in range(a, e, 2):                        # mov #n,Rm / add #n,Rm
        if o != skip and d[o + 1] >> 4 in (7, 14) and d[o] in new: used[d[o]] += 1; d[o] = new[d[o]]
    assert tuple(used.values()) == count, used; assert struct.unpack_from('<I', d, at) == (1000,) and records * new[76] <= 76000; struct.pack_into('<I', d, at, records); return bytes(d)


SMALL, HIGH = 6, {1: 24, 14: 22, 15: 21, 4: 26}         # font 6: 18 px, 21 px a line
LONG = 316


def width(t, z=18): return sum(int(W[sw3_font.code(c)]) for c in t) * z / 26


W = sw3_font.widths()


def roll(t):
    """(line, small letters?): two names in even columns that stay clear of the picture beside them"""
    m = re.match(r'(\s*\S.*?)\s{3,}(\S.*)$', t)
    if not m: return t, t.strip().startswith('Asakusa Hanayashiki')
    a, b = m.groups(); x = max(162, width(a) + 8); a += ' ' * round((x - width(a)) / width(' ')); assert width(a + b) <= LONG and len(a + b) <= 54, t; return a + b, True


def fonts(d, small):
    """d = code of the script S0410; the lines with these numbers in small letters, the space between the lines stays"""
    n = 0
    for o in range(0, struct.unpack_from('<I', d, 4)[0] - 20, 2):
        c, lo, hi, f, gap, *op = struct.unpack_from('<10H', d, o)
        if c == 0x10 and not hi and lo in small and f >> 12 == 8 and 0x2603 in op and 1 not in op[:op.index(0x2603)]:
            f &= 0x7ff; n += 1; struct.pack_into('<H', d, o + 6, 0x8000 | SMALL)
            if gap >> 12 == 8 and op[0] == 0x2603: struct.pack_into('<H', d, o + 8, gap + HIGH[f] - 21)
    assert n == len(small), (n, len(small))



def fonts3(d, S):
    """Sakura 3, script S1106: names beside a picture have 305 px; a group with a wider line gets small letters"""
    size, L = {1: 22, 14: 22}, []
    for o in range(6, struct.unpack_from('<I', d, 4)[0] - 1, 2):
        t, f, gap, op = struct.unpack_from('<4H', d, o - 6)
        if op == 0x2603 and 0x8000 | 799 <= t < 0x8000 | 1236 and f >> 12 == 8: L.append((o, t & 0x7ff, f & 0x7ff, gap))
    def wide(t, z):
        b, i, w = S[t], 0, 0
        while i < len(b): k = 2 if b[i] > 128 else 1; w += int(W[b[i] << 8 | b[i + 1] if k == 2 else sw3_font.code(chr(b[i]).replace('`', ' '))]); i += k
        return w * z / 26
    n = i = 0
    while i < len(L):
        j = i
        while j < len(L) and L[j][2] in size and L[j][2] == L[i][2]: j += 1
        if any(wide(t, size[f]) > 305 for _, t, f, _ in L[i:j]):
            for o, t, f, gap in L[i:j]:
                assert wide(t, 18) <= 305 and gap >> 12 == 8, S[t]; struct.pack_into('<2H', d, o - 4, 0x8000 | SMALL, gap + HIGH[f] - 21); n += 1
        i = max(j, i + 1)
    for _, t, f, _ in L: assert f in size or wide(t, 18) <= 305, S[t]
    print('staff roll of Sakura 3: %d of %d lines in small letters' % (n, len(L)))


if __name__ == '__main__':
    a, x = pictures(disc('s4').read(DAT), disc('s4').read(IDX)); module(disc('s4').read(BIN)); Sh = Image.new('RGB', (1930, 2 * 484 + 480))
    for k, g in enumerate([(0, 1), (2, 3), (4, 5, 6), (7, 8, 9), (10, 11), (30, 31), (32, 33), (34, 35), (36,)]):
        im = Image.new('RGBA', FULL, (235, 200, 215, 255) if k == 4 else (150, 110, 100, 255) if k > 4 else (0, 0, 0, 255))
        for n in g: im.alpha_composite(Image.fromarray(picture(n)))
        Sh.paste(im.convert('RGB'), (k % 3 * 645, k // 3 * 484))
    Sh.save(sys.argv[1]); print('ok', len(a) - disc('s4').g.files[DAT][1] if hasattr(disc('s4'), 'g') else '')
