"""Sakura 4, start of the game (ADVDATA/CG_ALL1.DAT 56dc808..5ab0808): poem, title card, opening credits, logos, place plates, enemy cards, status plates"""
import functools
import numpy as np
from PIL import ImageChops, ImageFilter, ImageFont
from sw3_gfx import *
from sw3_art_titles import FULL, Z, area, down, flat, grow, put, shape, soft, wide
from sw4_art_system import CREAM, RIBBON, behind, japanese, letters

CG = 's4:ADVDATA/CG_ALL1.DAT@%s#0'
WHITE, BLACK, PALE, BROWN = (255, 255, 255), (0, 0, 0), (238, 238, 238), (85, 51, 17)


def steps(m, n): return m.point([round(v * n / 255) * 255 // n for v in range(256)])


def coarse(im, n=3):
    """white on black with few greys"""
    im.paste(Image.merge('RGBA', [steps(c, n) for c in im.split()]))


# --- poem ---------------------------------------------------------------------------------------------------------------------
# EV01001EFF00.BE1 uncovers it in eight steps: a black cover per line, then one that leaves its first part free. The Japanese has columns; mask() makes them rows
POEM = (165, 'Life is short,', 'so fall in love, ye maidens,'), (215, 'before the crimson', 'fades from your lips,'), (265, 'before the hot blood', 'cools within you,'), (315, 'for there may be no', 'tomorrow.')     # middle of the line, first and second part
ROWS = 0, 190, 240, 290, 480
def split(a): return round(110 + ImageFont.truetype(K, 28).getlength(a + ' '))


def mask(d):
    """eight covers of four corners (x, y, then three numbers): each line whole, then its second part"""
    d = bytearray(d)
    for i in range(8):
        r = i // 2; x = split(POEM[r][1]) - 3 if i % 2 else 0
        for k, (cx, cy) in enumerate(((x, ROWS[r]), (x, ROWS[r + 1]), (640, ROWS[r]), (640, ROWS[r + 1]))):
            q = 0x1014 + 0xb0 * i + 20 * k; old = struct.unpack_from('<5i', d, q); assert old[2:] == (0, 0, 0) and 0 <= old[0] <= 640 and 0 <= old[1] <= 480, (i, k, old); struct.pack_into('<2i', d, q, cx, cy)
    return bytes(d)


@functools.partial(T.__setitem__, CG % '56dc808')
def _(im):
    im.paste(BLACK + (255,), (0, 0) + im.size)
    for y, a, b in POEM: word(im, (110, y - 22, 638, y + 22), a, WHITE, font=K, size=28, align='l'); word(im, (split(a), y - 22, 638, y + 22), b, WHITE, font=K, size=28, align='l')
    coarse(im)


@functools.partial(T.__setitem__, CG % '56e1808')
def _(im): im.paste(BLACK + (255,), (0, 0) + im.size); word(im, (120, 200, 520, 280), 'Sakura Wars 4', PALE, font=K, size=52); coarse(im)


# --- opening credits ------------------------------------------------------------------------------------------------------------
def glow(m, ink=4, edge=4):
    """white letters with the brown edge of the originals; few steps, or the packed picture outgrows its place"""
    L = flat(steps(soft(down(grow(m, 2.5)), 1.4, .95), edge), BROWN); L.alpha_composite(flat(steps(down(m), ink), PALE)); return L


# places on the screen as EV01001.SBN sets them: (36, 43), (227, 43) and (228, 262), (421, 262), that is 3 px between the upper two pictures and 5 between the lower two


def fit(w, *parts, top=150, sq=(1, .9, .8, .7, .62)):
    """largest common size of the parts, narrowed only as far as needed: [(mask, baseline)]"""
    z, q = next((z, q) for z in range(top, 20, -2) for q in sq if all(ImageFont.truetype(S, z).getlength(p) * q <= w for p in parts)); return [shape(p, S, z, 0, q) for p in parts]


def credit(names, *words):
    """words = (parts, number of the first picture): each part has a picture of its own, so that the gap falls between two letters"""
    def op(parts, i):
        def draw(im): m, base = fit(180, *parts)[i]; w = m.width / Z; return glow(put(m, (188 - w) / 2 if len(parts) == 1 else 2 if i else 185 - w, 133 - base / Z)).crop((0, 0) + im.size)
        return draw
    for parts, first in words:
        for i in range(len(parts)): T[CG % names[first + i]] = op(parts, i)


def role(n, t):
    def op(im): m, base = fit(600, t, top=34, sq=(1, .92))[0]; return glow(put(m, 320 - m.width / Z / 2, 35 - base / Z)).crop((0, 0) + im.size)
    T[CG % n] = op


def row(names, x0, step, w, t, top, edge):
    """a name over a row of pictures that overlap on the screen: each draws only its own share"""
    def op(i):
        def draw(im):
            m, base = whole(); L = glow(put(m, x0 + (step * (len(names) - 1) + w - m.width / Z) / 2, 76 - base / Z), 3, edge); x = x0 + i * step; c = (w - step) // 2
            im = L.crop((x, 0, x + w, im.height)); im.putalpha(ImageChops.multiply(im.getchannel('A'), area([(c if i else 0, 0), (w - c if i < len(names) - 1 else w, 0), (w - c if i < len(names) - 1 else w, 200), (c if i else 0, 200)], size=im.size))); return im
        return draw
    whole = functools.cache(lambda: fit(step * (len(names) - 1) + w - 24, t, top=top, sq=(.9, .8, .72))[0])
    for i, n in enumerate(names): T[CG % n] = op(i)


for n, t in (('5724008', 'Chief Executive Producer'), ('576b808', 'General Producer'), ('57a7008', 'Original Character Design'), ('57ec008', 'Character Design, Chief Animation Director'), ('582e008', 'Music Composed and Directed by'),
             ('586a008', 'Story and Screenplay'), ('58ac008', 'Main Mecha Design'), ('58ee008', 'Executive Producer')): role(n, t)
credit(('5726008', '5728008', None, '5729008'), (('Te', 'tsu'), 0), (('Kayama',), 3))
credit(('576e008', '5770008', '5771808', '5773008'), (('O', 'ji'), 0), (('Hi', 'roi'), 2))
credit(('57a9808', '57ac808', '57ae808', '57b1008'), (('Kos', 'uke'), 0), (('Fujis', 'hima'), 2))
credit(('57f0008', '57f2808', '57f4808', '57f7008'), (('Hide', 'nori'), 0), (('Matsu', 'bara'), 2))
credit(('5830008', '5831008', '5832808', '5834808'), (('Ko', 'hei'), 0), (('Tan', 'aka'), 2))
credit(('58af008', '58b0808', '58b3008', '58b5808'), (('Mi', 'ka'), 0), (('Akit', 'aka'), 2))
credit(('58f1008', '58f3008', '58f5808', '58f8008'), (('Nori', 'yoshi'), 0), (('O', 'ba'), 2))
row(('586b808', '586c808', '586d808', '586e808', '586f808', '5870808', '5871808'), 0, 88, 112, 'Satoru Akahori', 88, 2)
row(('5872808', '5873808', '5874808', '5875808', '5876008', '5876808'), 36, 92, 112, 'Hiroyuki Kawasaki', 80, 1)


# --- logos: the one of the title screen on a clear picture ----------------------------------------------------------------------
def logo(dx, dy, whole):
    def op(im):
        new = Image.new('RGBA', FULL); new.paste(im, (-dx, -dy)); m = japanese().copy(); a = np.array(new); a[wide(np.asarray(m) > 0, 17) & (a[..., 3] < 250) & (a[..., :3].max(-1) < 90)] = 0; new = Image.fromarray(a)       # the last of their shadow
        if whole: m.paste(0, (0, 278, 640, 480))
        new.paste((0,) * 4, (0, 0), m)
        B, E = behind().copy(), letters().copy()
        if not whole: B.putalpha(ImageChops.multiply(B.getchannel('A'), area([(464, 186), (421, 224), (421, 234), (464, 234)]))); clear(E, (0, 284, 640, 480))
        else: new.paste(CREAM + (255,), RIBBON)
        B.putalpha(ImageChops.multiply(B.getchannel('A'), m)); E.putalpha(steps(E.getchannel('A'), 5)); new.alpha_composite(B); new.alpha_composite(E); out = Image.new('RGBA', im.size); out.paste(new, (dx, dy)); return out
    return op


T[CG % '58fa808'], T[CG % '5905008'] = logo(-45, -81, False), logo(-45, -33, True)


# --- place plates -------------------------------------------------------------------------------------------------------------------
def place(face, *labels):
    """face = rectangles that hold lettering; each row there gets its own see-through black back"""
    F = C       # narrow letters: the plate is made for a column

    def op(im):
        for x0, y0, x1, y1 in face:
            a = np.array(im); c = a[y0:y1, x0:x1]; q = np.where(c[..., :3].max(-1) > 0, 255, c[..., 3]); a[y0:y1, x0:x1] = 0; a[y0:y1, x0:x1, 3] = q.min(1)[:, None]; im.paste(Image.fromarray(a))
        for r, t, z in labels: word(im, r, t, PALE, shadow=(1, 1, BLACK), font=F, size=z, lead=1.05)
    return op


T[CG % '5918008'] = place([(78, 34, 116, 102), (14, 102, 58, 236)], ((70, 44, 130, 90), 'Asakusa', 17), ((4, 130, 68, 200), 'Hana-\nyashiki', 20))
T[CG % '591b008'] = place([(76, 34, 116, 102), (19, 74, 58, 254)], ((70, 44, 130, 90), 'Ginza', 21), ((4, 110, 68, 220), 'Grand\nImperial\nTheater', 19))
T[CG % '591e808'] = place([(62, 12, 98, 206), (12, 138, 60, 268)], ((54, 20, 104, 200), 'Super-\nDread-\nnought\nAir\nBattle-\nship', 16), ((4, 190, 68, 240), 'Mikasa', 23))


# --- enemy cards ----------------------------------------------------------------------------------------------------------------------
def enemy(old, *labels):
    def op(im):
        a = np.asarray(im.convert('RGB')).astype(int); m = np.zeros(a.shape[:2], bool)
        for x0, y0, x1, y1 in old: m[y0:y1, x0:x1] = ((a.min(-1) > 150) & (np.ptp(a, -1) < 50))[y0:y1, x0:x1]
        m = wide(m, 9); fill(im, (0, 0) + im.size, lambda _: m, 0)
        for r, t, z in labels:
            L = Image.new('RGBA', im.size); word(L, r, t, BLACK, BLACK, 3, font=K, size=z, align='l'); im.alpha_composite(flat(soft(L.getchannel('A'), 2.5, .8), BLACK)); word(im, r, t, WHITE, font=K, size=z, align='l')
    return op


KIND = (40, 160, 300, 196), 'Demon Automaton', 26
T[CG % '5921808'] = enemy([(128, 106, 164, 246), (76, 204, 118, 286)], KIND, ((40, 196, 300, 250), 'Steam Oni', 42))
T[CG % '5961008'] = enemy([(128, 106, 164, 244), (76, 208, 114, 346)], KIND, ((40, 196, 300, 250), 'Shikami', 42))
T[CG % '59a5008'] = enemy([(128, 106, 164, 244), (76, 166, 118, 346)], KIND, ((40, 196, 300, 250), 'Hakushiki', 42))
T[CG % '59e9808'] = enemy([(72, 164, 154, 330)], ((40, 190, 320, 270), 'Shintai', 58))


# --- status plates ------------------------------------------------------------------------------------------------------------------------
def status(t):
    def op(im):
        a = np.array(im); r = slice(30, 98), slice(23, 226); c = a[r].astype(float); ink = c[..., :3].max(-1) < 40; q = c[wide(ink, 5) & ~wide(ink, 3)]; hot = q[np.argsort(q.sum(-1))[-len(q) // 3:]].mean(0)
        a[32:96, 21:226] = a[92 + np.arange(64) % 4, 24:25]       # stripes four rows high; the lettering leaves the last four free
        im.paste(Image.fromarray(a))
        L = Image.new('RGBA', im.size); word(L, (24, 30, 225, 96), t, BLACK, font=S, maxs=39); m = L.getchannel('A'); g = np.asarray(soft(m.filter(ImageFilter.MaxFilter(5)), 2.2, 1.1))[..., None] / 255
        a = np.asarray(im).astype(float); a = a * (1 - g) + hot * g; im.paste(Image.fromarray(a.astype('u1'))); im.alpha_composite(L)
    return op


for t, *N in (('Malfunction', '5a2e808', '5a31008'), ('Out of Control', '5a33808', '5a36808'), ('Connecting', '5a39808', '5a3c808')):
    for n in N: T[CG % n] = status(t)


def data(im):
    clear(im, (38, 0, 167, 16)); clear(im, (48, 25, 170, 51)); word(im, (38, 0, 167, 16), 'High-Mobility Arms [Gale]', WHITE, font=B, align='r', maxs=14)
    for y, t in (25, 'Spirit 402/281  Durability 653/843'), (33, 'Attack 124+12=136'), (41, 'Move 10  Special, Normal Range 8412'): word(im, (44, y, 167, y + 9), t, WHITE, font=C, size=8, align='r')


T[CG % '5a41808'] = T[CG % '5a42808'] = data
