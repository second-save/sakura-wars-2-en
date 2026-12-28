"""Card game of Sakura 2 (0000DAIF.BIN): sprites of CARD_DAT.ALL and the tutorial at the end of CARD_HI.ALL.
The game shows CARD_HI.ALL, where every sprite file has its pictures again at twice the size, plain and in the same order (HI: large member -> its sprite file).
Sprite file: SEGA SPR head, at 0x100 16 bytes and 2048 big-endian 555 colours, at 0x1110 u16 count and per picture u16 w, h, type (4 = 8 bits, 0 = 4 bits), palette start, u32 offset, u32 size.
sw2_cards.py OUT.png HI-OFFSET.. : the large pictures of these files"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


HI = {0x28000: 0xd000, 0x2f800: 0x11800, 0xd8000: 0x3d800, 0x124800: 0x58800, 0x3b0000: 0xfc000, 0x3c6000: 0x105000, 0x3d9000: 0x10c000, 0x3e0800: 0x10f800}


class Spr:
    def __init__(s, d, big=None):
        s.d = bytearray(d); assert d[:8] == b'SEGA SPR'
        c = np.frombuffer(d, '>u2', 2048, 0x110).astype(int); s.pal = np.stack([c & 31, c >> 5 & 31, c >> 10 & 31], 1) * 255 // 31
        n, = struct.unpack_from('>H', d, 0x1110); s.ent = [struct.unpack_from('>4H2I', d, 0x1120 + 16 * i) for i in range(n)]; s.base = 0x1120 + 16 * n
        if big: s.d, s.base, s.ent = bytearray(big), 0, [(2 * w, 2 * h, t, p, 4 * o, 4 * z) for w, h, t, p, o, z in s.ent]; assert max(e[4] + e[5] for e in s.ent) == len(big)

    def get(s, i):
        """palette indices, 0 = clear"""
        w, h, t, p, o, z = s.ent[i]; a = np.frombuffer(bytes(s.d[s.base + o:s.base + o + z]), np.uint8)
        return (a if t == 4 else np.stack([a >> 4, a & 15], 1).ravel()).reshape(h, w)

    def put(s, i, a):
        w, h, t, p, o, z = s.ent[i]; a = np.asarray(a, np.uint8); assert a.shape == (h, w) and (t == 4 or a.max() < 16); a = a.ravel()
        s.d[s.base + o:s.base + o + z] = (a if t == 4 else a[::2] << 4 | a[1::2]).tobytes()

    def rgb(s, i, back=(0, 90, 0)):
        a = s.get(i).astype(int); v = s.pal[s.ent[i][3] + a].astype(np.uint8); v[a == 0] = back; return v


def raw(name='CARD_DAT.ALL', disc='s2d1'): return open('%s/work/%s/SAKURA3/%s' % (ROOT, disc, name), 'rb').read()


Q = 4
NAMES = ['Sakura', 'Kohran', 'Sumire', 'Iris', 'Maria', 'Kanna', 'Orihime', 'Leni', 'Ogami', 'Kaede', 'Tsubaki', 'Kasumi', 'Yuri', 'Tsubomi', 'Kayama', 'Saki']
PLATES = ['Sakura\nShin-\nguji', 'Sumire\nKan-\nzaki', 'Maria\nTachi-\nbana', 'Kanna\nKiri-\nshima', 'Iris', 'Kohran\nLi', 'Orihime\nSoletta', 'Leni\nMilch-\nstrasse']
CARDS = ['Millionaire', 'How to Play', 'Your Rivals', 'Reward Art', 'Options', 'Quit Cards']
TITLES = ['Play Millionaire', 'How to Play', 'Options', 'Choose Your Rivals', 'View Reward Art', 'Quit Cards']
TOPICS = ['Game Flow', 'Controls', 'The Joker', 'Swapping Cards', 'Passing', 'Revolution', 'Scoring', 'The Downfall']


def mask(w, h, t, font, sw=0, maxs=99, align='c', rot=0, pad=1):
    """(letters, letters with outline), 0..1, the largest size that fits"""
    from PIL import Image, ImageDraw, ImageFont
    W, H = (h, w) if rot in (90, -90) else (w, h); L = t.split('\n')
    for z in range(maxs, 5, -1):
        f = ImageFont.truetype(font, z * Q); tw = max(f.getlength(l) for l in L) / Q + 2 * (sw + pad); up = -f.getbbox('H', anchor='ls')[1] / Q; low = max(0, f.getbbox(L[-1], anchor='ls')[3] / Q)
        if tw <= W and up + (len(L) - 1) * z * 1.1 + low + 2 * sw <= H: break
    a, b = Image.new('L', (W * Q, H * Q)), Image.new('L', (W * Q, H * Q)); y = min((H - up - (len(L) - 1) * z * 1.1) / 2 + up, H - sw - low - (len(L) - 1) * z * 1.1)
    for k, l in enumerate(L):
        x = {'c': (W * Q - f.getlength(l)) / 2, 'l': (sw + pad) * Q, 'r': (W - sw - pad) * Q - f.getlength(l)}[align]; p = (x, (y + k * z * 1.1) * Q)
        ImageDraw.Draw(a).text(p, l, 255, font=f, anchor='ls'); ImageDraw.Draw(b).text(p, l, 255, font=f, anchor='ls', stroke_width=round(sw * Q))
    out = [i.resize((W, H), Image.BOX) for i in (a, b)]
    if rot: out = [i.rotate(rot, expand=rot in (90, -90), resample=Image.BICUBIC) for i in out]
    return [np.asarray(i) / 255 for i in out]


def nearest(s, i, rgb, allowed):
    P = s.pal[s.ent[i][3] + allowed.astype(int)]; return allowed[((rgb[..., None, :] - P) ** 2).sum(-1).argmin(-1)]


def lit(v): return v @ (.3, .59, .11)


def free(s, ids, t, font, sw=2, dark=True, shadow=0, **k):
    """t over the pictures ids side by side, all lettering on a clear ground: rows keep the colour the Japanese letters had there"""
    A = np.concatenate([s.get(i) for i in ids], 1); e = s.ent[ids[0]][3]; v = s.pal[e + A.astype(int)].astype(float); on = A > 0; l = lit(v); cut = (l[on].min() + l[on].max()) / 2
    edge = on & ((l < cut) if dark else (v.min(-1) > 235)); ink = on & ~edge; h, w = A.shape; ys = np.flatnonzero(ink.sum(1) > 2)
    rows = np.stack([np.interp(np.arange(h), ys, [np.median(v[y][ink[y]][:, c]) for y in ys]) for c in range(3)], 1); rim = np.median(v[edge], 0)
    m, o = mask(w - shadow, h - shadow, t, font, sw, **k); m, o = (np.pad(x, ((0, shadow), (0, shadow))) for x in (m, o))
    if shadow: o = np.maximum(o, np.pad(o, ((shadow, 0), (shadow, 0)))[:h, :w])
    ty = np.flatnonzero(m.max(1) > .3); y = np.interp(np.arange(h), (ty[0], ty[-1]), (ys[0], ys[-1])).astype(int)       # the whole colour run fits the new letters
    rgb = rows[y][:, None] * m[..., None] + rim * (1 - m[..., None]); new = np.where(o > .5, nearest(s, ids[0], rgb, np.unique(A[on])), 0); x = 0
    for i in ids: s.put(i, new[:, x:x + s.ent[i][0]]); x += s.ent[i][0]


def over(s, i, rect, hit, t, font, col=None, rim=None, sw=0, grow=1, flat=False, shadow=0, tone=None, **k):
    """t in rect of picture i over its own ground; hit(rgb) = the Japanese lettering, filled in from around it"""
    import sw1_gfx as G
    from PIL import Image
    a = s.get(i).copy(); x0, y0, x1, y1 = rect; v = s.pal[s.ent[i][3] + a.astype(int)].astype(np.uint8); w = np.zeros(a.shape, bool); w[y0:y1, x0:x1] = True; allowed = np.unique(a[a > 0])
    H = hit(v.astype(int)) & w
    for _ in range(grow): H = H | np.roll(H, 1, 0) | np.roll(H, -1, 0) | np.roll(H, 1, 1) | np.roll(H, -1, 1)
    H &= w & (a > 0); z = v.astype(float)
    if flat or tone: z[H] = tone or np.median(v[w & ~H & (a > 0)], 0)
    else:
        im = Image.fromarray(v).convert('RGBA'); G.inpaint(im, rect, lambda p: H[y0:y1, x0:x1], 0); z = np.array(im.convert('RGB')).astype(float)
    if t:
        m, o = mask(x1 - x0, y1 - y0, t, font, sw, **k); C = z[y0:y1, x0:x1]
        if shadow: d = np.pad(m, ((shadow, 0), (shadow, 0)))[:m.shape[0], :m.shape[1], None]; C[:] = C * (1 - d) + np.array(rim) * d
        elif rim: C[:] = C * (1 - o[..., None]) + np.array(rim) * o[..., None]
        C[:] = C * (1 - m[..., None]) + np.array(col) * m[..., None]
    ch = (np.abs(z - v).max(-1) > 6) & (a > 0); a[ch] = nearest(s, i, z[ch], allowed); s.put(i, a)


def tilted(v):
    y, x = np.mgrid[:96, :80]; x = x - 40; y = y - 48; c, n = np.cos(np.radians(27)), np.sin(np.radians(27)); return (abs(x * c + y * n) < 13) & (abs(y * c - x * n) < 31)


def raised(v):
    """lettering with a light and a dark edge on a cloudy ground"""
    from PIL import Image, ImageFilter
    L = lit(v); im = Image.fromarray(np.pad(L, 24, 'reflect').astype(np.uint8)); return abs(L - np.asarray(im.filter(ImageFilter.MedianFilter(47))).astype(float)[24:-24, 24:-24]) > 9


def dark(c): return lambda v: v.max(-1) < c


def d8000(s):
    import sw1_gfx as G
    over(s, 0, (4, 4, 252, 44), lambda v: v.min(-1) < 250, 'Back to Menu', G.R, (0, 0, 0), flat=True, maxs=32); over(s, 1, (4, 4, 252, 44), lambda v: v.min(-1) < 250, 'Back to Menu', G.R, (175, 175, 175), flat=True, maxs=32)
    over(s, 2, (0, 0, 80, 96), tilted, 'OK', G.B, (50, 35, 35), grow=0, tone=(163, 138, 118), rot=-27, maxs=20)
    for i, t in ((11, 'Choose Three Rivals'), (12, 'Choose a Rival')): over(s, i, (14, 5, 306, 46), lambda v: (v.min(-1) > 215) | (v.max(-1) < 120), t, G.R, (255, 255, 255), (20, 40, 70), grow=2, shadow=2, maxs=30)
    for i, t in enumerate(PLATES, 15): over(s, i, (8, 8, 56, 172), lambda v: v[..., 0] >= 0, t, G.C, (45, 25, 30), grow=0, tone=(207, 178, 152), maxs=19)


def x124800(s):
    import sw1_gfx as G
    for i, t in enumerate(NAMES, 3): free(s, [i], t, G.R, 1, shadow=1, maxs=25)
    over(s, 19, (9, 5, 65, 29), lambda v: v[..., 0] >= 0, 'Pass', G.R, (250, 250, 240), (50, 45, 40), tone=(124, 120, 100), grow=0, shadow=1, maxs=22)
    free(s, [39], 'Pass', G.B, 3, maxs=74); free(s, [40], 'Keep Playing', G.R, 1, shadow=1, maxs=25); free(s, [41], 'Quit Game', G.R, 1, shadow=1, maxs=25); free(s, [42], 'Pass', G.R, 1, shadow=1, maxs=25)
    free(s, [43], 'Revolution!!', G.B, 6, dark=False, maxs=80)
    free(s, [44, 45, 46], 'Millionaire', G.B, 6, dark=False, maxs=80); free(s, [48, 49, 50], 'Beggar', G.B, 6, dark=False, maxs=100)
    free(s, [63, 64], 'Downfall', G.B, 6, dark=False, maxs=90)
    for i, t in zip((52, 53, 54, 55), ('Millionaire', 'Rich', 'Poor', 'Beggar')): free(s, [i], t, G.C if i == 52 else G.R, 1, shadow=1, maxs=25)


def x3b0000(s):
    import sw1_gfx as G
    old = {i: s.get(i).copy() for i in range(10, 34)}
    for i, t in enumerate(CARDS, 10):
        a = s.get(i).copy(); e = s.ent[i][3]; v = s.pal[e + a.astype(int)]; L = lit(v); ink = (a > 0) & (L < 235); ink[:3] = ink[-3:] = False; ink[:, :3] = ink[:, -3:] = False
        inner = np.roll(a == 0, 2, 0) | np.roll(a == 0, -2, 0) | np.roll(a == 0, 2, 1) | np.roll(a == 0, -2, 1); white = np.bincount(a[a > 0]).argmax(); blue = v[..., 2] > v[..., 0] + 25
        a[ink & ~inner & ~blue] = white; n = np.flatnonzero(a[4:156, 100] == 0); end = 4 + (n[0] if len(n) else 100)
        r = np.zeros(a.shape); a[8:19, 8:112] = white; m = mask(104, 13, t, G.C, maxs=15)[0]; r[6:19, 8:112] = m     # the card is 120 wide; the name stands in a wider upper border
        ch = (r > .15) & (a > 0); g = 255 - r[..., None] * np.array((225, 225, 225)); a[ch] = nearest(s, i, g[ch], np.unique(old[i][old[i] > 0])); s.put(i, a)
    for j in range(16, 34):             # pieces of these cards, for the cursor
        i, k = 11 + (j - 16) // 4, j % 4; i += k > 1; y, x = ((16, 0), (16, 96), (0, 0), (144, 0))[k]; h, w = old[j].shape
        cut = lambda a: np.pad(a, ((0, 0), (4, 0)))[y:y + h, x:x + w]; assert (cut(old[i]) == old[j]).all(), j; s.put(j, cut(s.get(i)))
    for i, t in enumerate(TITLES, 34): free(s, [i], t, G.R, 1, shadow=1, maxs=27)


def x3c6000(s):
    import sw1_gfx as G
    for i, on in ((3, 0), (6, 0), (8, 1), (11, 1)):
        hit = raised; c, r = ((255, 255, 255), (25, 70, 105)) if on else ((70, 115, 145), None); k = dict(shadow=2) if on else {}
        over(s, i, (6, 4, 270, 44), hit, 'Card Design' if i in (3, 8) else 'Voices', G.R, c, r, grow=2, align='l', maxs=31, **k)
        if i in (6, 11):
            over(s, i, (340, 4, 402, 44), hit, 'On', G.R, c, r, grow=2, maxs=31, **k); over(s, i + 1, (1, 4, 46, 44), hit, 'Off', G.C, c, r, grow=2, maxs=31, **k)
    over(s, 13, (2, 3, 414, 38), raised, 'A: Change     B: Exit', G.R, (180, 100, 150), grow=2, maxs=30)


def topics(s):
    import sw1_gfx as G
    for i, t in enumerate(TOPICS, 12): over(s, i, (8, 8, 184, 88), dark(150), t.replace(' ', '\n') if t == 'Swapping Cards' else t, G.R, (10, 10, 10), flat=True, maxs=30)
    over(s, 20, (12, 10, 244, 112), dark(200), 'End the\nexplanation?', G.R, (10, 10, 10), flat=True, maxs=30)
    for x0, x1, t in ((24, 104, 'Yes'), (142, 226, 'No')): over(s, 20, (x0, 112, x1, 148), dark(200), t, G.R, (10, 10, 10), flat=True, maxs=30)


def tilemap(big, tab, draw):
    """picture of 20 x 14 tiles of 32 x 32 (16 bits a pixel, at most 64 tiles in one 256 x 256 twiddled page; map: u32, x << 8 | y); draw(1555 picture) -> new one"""
    S = np.array([sum((v >> b & 1) << 2 * b for b in range(8)) for v in range(256)]); W = S[:, None] | S[None] << 1; page = np.frombuffer(big, '<u2')[W]
    M = np.frombuffer(tab, '<u4', 280, 40).reshape(14, 20); a = np.zeros((448, 640), '<u2'); T, new = {}, []
    for y in range(14):
        for x in range(20): v = int(M[y, x]) & 0xffff; a[32 * y:32 * y + 32, 32 * x:32 * x + 32] = page[v & 255:(v & 255) + 32, v >> 8:(v >> 8) + 32]
    a = draw(a).astype('<u2'); out = np.full((256, 256), a[0, 0], '<u2')
    for y in range(14):
        for x in range(20):
            t = a[32 * y:32 * y + 32, 32 * x:32 * x + 32]; k = T.setdefault(t.tobytes(), len(T)); ty, tx = (sum((k >> 2 * b + c & 1) << b for b in range(3)) * 32 for c in (0, 1)); out[ty:ty + 32, tx:tx + 32] = t; new.append(tx << 8 | ty)
    assert len(T) <= 64, len(T); o = np.zeros(65536, '<u2'); o[W] = out; tab = bytearray(tab); struct.pack_into('<H', tab, 8, len(T)); tab[40:40 + 1120] = np.array(new, '<u4').tobytes()
    return o.tobytes(), bytes(tab)


def c1555(v): v = np.clip(v, 0, 255).astype(int); return 0x8000 | (v[..., 0] * 31 + 127) // 255 << 10 | (v[..., 1] * 31 + 127) // 255 << 5 | (v[..., 2] * 31 + 127) // 255


def motto(a):
    """the first screen: the motto of the game turned into a joke"""
    import sw1_gfx as G
    a = a.copy(); paper = a[200, 5]; a[192:256] = paper; m = mask(576, 60, '~ Thou Shalt Not Play Thyself to Death ~', G.K, maxs=44)[0][..., None]
    a[194:254, 32:608] = np.where(m[..., 0] > .03, c1555(np.array((255, 255, 255)) * (1 - m) + np.array((255, 130, 215)) * m), paper); return a


def showdown(a):
    """red letters, white in the middle, dark shadow to the right, on a clear ground"""
    import sw1_gfx as G
    clear = a[-1, -1]; m = mask(372, 116, 'Showdown!!', G.B, 3, maxs=90)[1]; m = np.asarray(m); h = m.shape[0]; d = np.pad(m, ((5, 0), (6, 0))); out = np.full_like(a, clear); m = np.pad(m, ((0, 5), (0, 6)))
    ys = np.flatnonzero(m.max(1) > .3); t = np.clip((np.arange(h + 5) - ys[0]) / (ys[-1] - ys[0]), 0, 1); k = abs(2 * t - 1)[:, None, None]; col = (np.array((250, 240, 240)) * (1 - k) + np.array((255, 70, 65)) * k) * np.ones(m.shape + (1,))
    rgb = col * m[..., None] + np.array((60, 5, 5)) * (1 - m[..., None]); on = np.maximum(m, d) > .45; r = out[4:4 + h + 5, 2:2 + m.shape[1]]; r[on] = c1555(rgb)[on]; return out


MAPS = {0x8b800: (0x8d000, motto), 0xe9800: (0xee000, showdown)}
TEXT = 0x3f1000


def tutorial(d, units):
    """the messages of the tutorial (u32 count, u32 offsets, Shift-JIS lines joined by //, last letter = the voice's code) with text/sw2/cards.txt; units(line) -> font codes"""
    import sw2_text
    n, = struct.unpack_from('<I', d); O = struct.unpack_from('<%dI' % n, d, 4); E = open(ROOT + '/text/sw2/cards.txt').read().splitlines(); assert len(E) == n; out, at = b'', []
    for o, t in zip(O, E):
        old = d[o:d.index(b'\0', o)]; L = t.split('|')
        if len(L) == 1:
            for px in (300, 340, 380, 420):         # the narrowest box that needs no more than three lines, else four
                L = ['']
                for w in t.split(): L[-1:] = [(L[-1] + ' ' + w).strip()] if sw2_text.width((L[-1] + ' ' + w).strip()) <= px else [L[-1], w]
                if len(L) <= 3: break
        U = [units(l) for l in L]; assert len(L) <= 4 and sum(map(len, U)) <= 48, t
        at.append(4 + 4 * n + len(out)); out += b'//'.join(struct.pack('>%dH' % len(u), *u) for u in U) + old[-1:] + b'\0'
    return struct.pack('<%dI' % (n + 1), n, *at) + out


DRAW = {0xd8000: d8000, 0x124800: x124800, 0x3b0000: x3b0000, 0x3c6000: x3c6000, 0x3d9000: topics, 0x3e0800: topics}


def members(d, small):
    """{offset in CARD_HI.ALL: English member, unpacked}"""
    out = {o: english(o, s8c.unpack(d[o:]), s8c.unpack(small[HI[o]:])) for o in DRAW}
    for o, (t, f) in MAPS.items(): out[o], out[t] = tilemap(s8c.unpack(d[o:]), s8c.unpack(d[t:]), f)
    return out


def english(o, big, small): s = Spr(small, big); DRAW[o](s); return bytes(s.d)


if __name__ == '__main__':
    from PIL import Image, ImageDraw
    r, R = raw(), raw('CARD_HI.ALL'); im = Image.new('RGB', (1500, 3000), (90, 0, 90)); D = ImageDraw.Draw(im); x = y = row = 0
    for a in sys.argv[2:]:
        k = int(a, 16); s = Spr(s8c.unpack(r[HI[k]:]), s8c.unpack(R[k:])); b = Spr(s.d and s8c.unpack(r[HI[k]:]), english(k, bytes(s.d), s8c.unpack(r[HI[k]:])))
        for i, e in enumerate(s.ent):
            if (s.get(i) == b.get(i)).all(): continue
            w = max(e[0], 60)
            if x + w > 1500: x = 0; y += row + 4; row = 0
            D.text((x, y), '%s:%d' % (a, i), fill=(255, 255, 0)); im.paste(Image.fromarray(s.rgb(i)), (x, y + 11)); im.paste(Image.fromarray(b.rgb(i)), (x, y + 13 + e[1])); x += w + 4; row = max(row, 2 * e[1] + 14)
    im.crop((0, 0, 1500, y + row + 4)).save(sys.argv[1])
