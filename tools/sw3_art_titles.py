"""Chapter cards, place and enemy plates, cast cards, the game's logo"""
import functools
import numpy as np
from PIL import ImageChops, ImageFilter, ImageFont
from sw3_gfx import *

A1, A2, A3 = 's3d1:ADVDATA/CG_ALL1.DAT@%s#0', 's3d2:ADVDATA/CG_ALL2.DAT@%s#0', 's3d3:ADVDATA/CG_ALL3.DAT@%s#0'
Z = 4       # supersampling
FULL = 640, 480
BIG = 640 * Z, 480 * Z


def down(im): return im.resize((im.width // Z, im.height // Z), Image.LANCZOS)


def shape(t, font, size, slant=0, squeeze=1.0):
    """mask of a line of text, Z times enlarged, cut to its ink; also the height of the baseline in it"""
    f = ImageFont.truetype(font, size * Z); w, h = int(f.getlength(t)) + size * 3 * Z, size * 2 * Z; m = Image.new('L', (w, h)); y = int(size * 1.3 * Z)
    ImageDraw.Draw(m).text((size * Z, y), t, 255, font=f, anchor='ls')
    m = m.transform(m.size, Image.AFFINE, (1, slant, -slant * y, 0, 1, 0), Image.BICUBIC); x0, y0, x1, y1 = m.getbbox(); m = m.crop((x0, y0, x1, y1))
    return m.resize((round(m.width * squeeze), m.height), Image.LANCZOS), y - y0


def put(m, x, y): c = Image.new('L', BIG); c.paste(m, (round(x * Z), round(y * Z))); return c


def grow(m, r):
    out = m
    for a in np.arange(0, 2 * np.pi, np.pi / 12): out = ImageChops.lighter(out, ImageChops.offset(m, round(r * Z * np.cos(a)), round(r * Z * np.sin(a))))
    return out


def flat(m, c): im = Image.new('RGBA', m.size, tuple(c) + (0,)); im.putalpha(m); return im


def soft(m, r, k=1.0): return m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * k)))


# --- chapter cards ------------------------------------------------------------------------------------------------------------
WH = (255, 255, 255)
CARDS = [       # name, episode, title, edge colour, middle colour, rim, glow
    (A1 % '6792808', 'Episode 1', 'Europe, City of Flowers', (154, 16, 58), (228, 64, 108), WH, WH),
    (A1 % '67c5008', 'Episode 2', 'The Cute Magician', (212, 98, 82), (242, 146, 92), WH, WH),
    (A1 % '67ff008', 'Episode 3', 'The Fair Pirate Maiden', (66, 76, 194), (74, 154, 236), WH, WH),
    (A1 % '682b008', 'Episode 4', 'The Thief Smells of Roses', (74, 122, 90), (100, 188, 106), (208, 230, 240), (170, 205, 215)),
    (A1 % '6853008', 'Episode 5', 'The Bride in Black', (90, 66, 114), (154, 98, 170), WH, (225, 235, 245)),
    (A2 % '47db008', 'Episode 6', 'Paris Holiday', (234, 104, 0), (236, 178, 50), WH, WH),
    (A2 % '480f008', 'Episode 7', 'Light from the East', (226, 58, 146), (236, 114, 186), WH, WH),
    (A2 % '484d808', 'Episode 8', 'The Angel Who Cannot Fly', (212, 34, 82), (222, 104, 182), (214, 202, 218), (170, 182, 208)),
    (A2 % '4875808', 'Episode 9', 'The Fenced-In Isle', (0, 0, 0), (180, 36, 28), WH, (215, 245, 255)),
    (A3 % '428b808', 'Episode 10', 'After God Has Gone', (90, 66, 82), (140, 124, 134), (228, 214, 228), (190, 165, 185)),
    (A3 % '42b3808', 'Final Episode', 'The City Lives', (40, 62, 130), (100, 136, 208), WH, (60, 110, 225))]


def lettering(card):
    """both lines of a card on a clear picture"""
    _, ep, title, edge, mid, rim, glow = card; out = Image.new('RGBA', FULL)
    for t, y, size, wide, plain in (ep, 180, 48, 300, True), (title, 266, 68, 548, False):
        size = next(z for z in range(size, 20, -1) if shape(t, S, z, .2, .94)[0].width <= wide * Z)
        m, base = shape(t, S, size, .2, .94); m = put(m, 320 - m.width / Z / 2, y - base / Z - (0 if plain else (68 - size) * .25))
        a = np.asarray(down(m)).any(1).nonzero()[0]; y0, y1 = a[0], y; g = np.zeros((480, 640, 4), 'uint8')
        k = np.clip(1.25 - np.abs((np.arange(480) - (y0 + y1) / 2) / ((y1 - y0) / 2)) * 1.25, 0, 1)[:, None] * (not plain)
        g[..., :3] = (np.array(edge) * (1 - k) + np.array(mid) * k)[:, None]; g[..., 3] = np.asarray(down(m))
        out.alpha_composite(flat(soft(down(grow(m, 3)), 2.2, .95), glow)); out.alpha_composite(flat(down(grow(m, 1.5)), rim)); out.alpha_composite(Image.fromarray(g))
    return out


def busy(im, r, v):
    """lettering on an out-of-focus photograph: whatever differs from its blurred surroundings"""
    a, b = (np.asarray(i.convert('RGB')).astype(float) for i in (im, im.filter(ImageFilter.GaussianBlur(r)))); return np.abs(a - b).max(-1) > v


def wide(m, n): return np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.MaxFilter(n))) > 0


def inked(im, e, m):
    a = np.asarray(im.convert('RGB')).astype(float); e, d = np.array(e, float), np.array(m, float) - e; t = np.clip(((a - e) @ d) / (d @ d), 0, 1)[..., None]; return np.abs(a - e - t * d).sum(-1) < 45


def clean(im, c):
    """the photograph without the Japanese; the French line is left as it is"""
    old = im.copy(); m = np.zeros((480, 640), bool); k = inked(im, *c[3:5])
    if c[1][0] == 'F': k |= inked(im, (44, 114, 204), (70, 140, 222))
    k = (busy(im, 6, 14) | k) & wide(k, 15)
    for x0, y0, x1, y1 in (234, 130, 406, 194), (48, 199, 600, 285): m[y0:y1, x0:x1] = k[y0:y1, x0:x1]
    m = wide(m, 7); f = np.zeros_like(m); f[286:328, 40:600] = busy(im, 4, 10)[286:328, 40:600]; m |= wide(f, 5)        # the French strokes must not run into the filling
    fill(im, (20, 120, 620, 332), lambda _: m[120:332, 20:620], 0); im.paste(old.crop((0, 286, 640, 480)), (0, 286))


def card(c):
    def op(im): clean(im, c); im.alpha_composite(lettering(c))
    return op


for c in CARDS: T[c[0]] = card(c)


# --- plates -------------------------------------------------------------------------------------------------------------------
def plate(t, y0, y1, x0, x1, size=20):
    """small line under the French name; every row of the plate has one colour there"""
    def op(im):
        a = np.array(im)
        for y in range(y0, y1): c, n = np.unique(a[y, x0:x1], axis=0, return_counts=True); a[y, x0:x1] = c[n.argmax()]
        im.paste(Image.fromarray(a)); word(im, (x0 - 10, 395 if y1 > 420 else 380, x1 + 10, 431 if y1 > 420 else 407), t, (240, 240, 238), shadow=(2, 2, (12, 14, 12)), font=S, size=size)
    return op


BEAST = '%s-type Steam Beast %s'
for n, t in (('7a77808', 'Triumphal Arch'), ('7a7d008', 'Concorde Square'), ('7a83008', 'Bastille Prison, Underground'), ('7a88808', 'Louvre Museum'), ('7a8e008', 'Paris Opera House'), ('7a93808', 'Champs-Élysées Avenue')): T[A1 % n] = plate(t, 380, 414, 110, 530)
for n, t in (('53f3808', 'Champs-Élysées Avenue'), ('53fa008', 'Eiffel Tower'), ('53ff008', 'Théâtre Chat Noir'), ('5404808', 'Notre-Dame Cathedral'), ('540a808', 'Aerial Battery Obscur')): T[A2 % n] = plate(t, 380, 414, 110, 530)
for n, t in (('4d4d808', 'Notre-Dame Cathedral'), ('4d53808', 'Éclair, Assault Type')): T[A3 % n] = plate(t, 380, 414, 110, 530)
for n, t in (('7a9a008', 'Steam Beast Pawn'), ('7aa3808', BEAST % ('Rabbit', 'Prélude')), ('7aaf808', BEAST % ('Snake', 'Berceuse')), ('7abc008', BEAST % ('Lion', 'Marche')), ('7ac9008', BEAST % ('Scorpion', 'Nocturne')), ('7ad7808', BEAST % ('Crow', 'Sérénade'))): T[A1 % n] = plate(t, 401, 438, 163, 477, 19)
T[A2 % '5410008'] = plate(BEAST % ('Squid', 'Symphonie'), 404, 438, 163, 477, 19)
for n, t in (('4d5a008', 'Calamité'), ('4d63808', BEAST % ('Fly', 'Aubade'))): T[A3 % n] = plate(t, 401, 438, 163, 477, 19)


# --- cast cards ---------------------------------------------------------------------------------------------------------------
def cast(name, voice, x, right=624):
    """the picture is made of 64x64 tiles and the empty ones are shared: letters only fit between y = 192 and 256, for Hanabi left of 576"""
    def op(im):
        im.paste(im.getpixel((620, 300)), (x - 6, 180, 640, 262)); L = [shape(t, S, 21, .2, .92) for t in (name, 'Voice: ' + voice)]; x1 = min(x + 14, right - L[1][0].width // Z)
        for (m, b), x0, y, c in zip(L, (min(x, x1), x1), (213, 247), ((255, 218, 212), (170, 112, 118))): im.alpha_composite(flat(down(put(m, x0, y - b / Z)), c))
    return op


for n, *a in (('4e08808', 'Erica Fontaine', 'Noriko Hidaka', 381), ('4e31008', 'Glycine Bleumer', 'Saeko Shimazu', 367), ('4e5b008', 'Coquelicot', 'Etsuko Kozakura', 388),
              ('4e83808', 'Lobelia Carlini', 'Kikuko Inoue', 390), ('4ea9008', 'Hanabi Kitaoji', 'Yoshino Takamori', 388, 571)): T[A3 % n] = cast(*a)


# --- logo: drawn once at the size of the title screen --------------------------------------------------------------------------
TITLE, GLOW = 's3d1:SYSLIST.AFS@a0800#0', 's3d1:SYSLIST.AFS@549810#0'
# left of the wing: only the Japanese letters and the small orange "Sakura Wars"
OLD = [(40, 142), (330, 142), (330, 167), (398, 169), (405, 172), (406, 185), (405, 200), (402, 215), (397, 228), (391, 248), (380, 258), (358, 271), (318, 276), (315, 272), (316, 256), (305, 253), (294, 258), (288, 268), (287, 280), (112, 280), (108, 291), (97, 288), (40, 280)]
WING = [(407, 166), (406, 185), (405, 200), (402, 215), (397, 228), (391, 242), (383, 255), (390, 262), (400, 260), (408, 252), (413, 240), (421, 222), (431, 214), (431, 195), (424, 168)]
BLOB = [(428, 219), (420, 225), (414, 232), (411, 240), (413, 248), (419, 255), (427, 261)]


def up(P): return [(x * Z, y * Z) for x, y in P]


def marble(base, *veins):
    """satin with soft slanted streaks, as in the original letters"""
    y, x = np.mgrid[0:480, 0:640].astype(float); c = np.ones((480, 640, 3)) * base
    for i, (v, sx, sy, sharp) in enumerate(veins):
        t = np.sin(x / sx + y / sy + 1.7 * np.sin(x / 41 + i) + 1.3 * np.sin(y / 23 + 2 * i)); k = np.clip(t * sharp - sharp + 1, 0, 1)[..., None]; c = c * (1 - k) + np.array(v) * k
    return Image.fromarray(c.astype('uint8')).convert('RGBA')


def fitted(t, box):
    m, _ = shape(t, K, 100); x0, y0, x1, y1 = box; return put(m.resize(((x1 - x0) * Z, (y1 - y0) * Z), Image.LANCZOS), x0, y0)


@functools.cache
def logo():
    """(layer with the English letters, their outline as a mask, letters of the ribbon as a mask)"""
    tit = Image.fromarray(original(TITLE)); L = Image.new('RGBA', FULL); L.alpha_composite(flat(ImageChops.multiply(soft(area(WING).filter(ImageFilter.MaxFilter(3)), 1.2, .8), area(OLD)), (70, 62, 60))); L.alpha_composite(flat(area(WING), (255, 251, 246)))
    b = Image.new('RGBA', BIG); d = ImageDraw.Draw(b); d.polygon(up(BLOB + [(432, 258), (432, 223)]), 255); teal = Image.fromarray(np.asarray(tit)[:, 433:434].repeat(640, 1)); teal.putalpha(down(b.getchannel('R'))); L.alpha_composite(teal); b.paste((0, 0, 0, 0), (0, 0) + BIG)
    for w, c in (5, (0, 0, 0, 255)), (2, (255, 255, 255, 255)): d.line(up(BLOB), c, w * Z, 'curve')
    L.alpha_composite(down(b))
    P = [(fitted('Wars', (247, 160, 423, 249)), marble((112, 62, 200), ((66, 62, 184), -70, 13, 1.6), ((182, 122, 234), 60, 15, 1.5))),
         (fitted('Sakura', (60, 160, 243, 262)), marble((248, 22, 92), ((255, 118, 208), 19, 14, 5)))]
    out = functools.reduce(ImageChops.lighter, [grow(m, 4.2) for m, _ in P]); L.alpha_composite(flat(soft(ImageChops.offset(down(out), 2, 2), 1.8, .75), (0, 0, 0)))
    for m, tex in P:
        for r, c in (4.2, (20, 20, 20)), (3.2, (226, 228, 226)), (1.9, (0, 0, 0)): L.alpha_composite(flat(down(grow(m, r)), c))
        tex.putalpha(down(m)); L.alpha_composite(tex)
    p = np.array(tit.crop((394, 170, 422, 200)).convert('RGB')).astype(int); k = (p[..., 0] > 215) & (p[..., 1] < 170) & (p[..., 2] > 140)     # the petal, moved: next to the s it would read as an apostrophe
    q = put(Image.fromarray((k * 255).astype('uint8')).resize((28 * Z, 30 * Z), Image.BICUBIC).point(lambda v: 255 if v > 110 else 0), 234, 148)
    L.alpha_composite(flat(down(ImageChops.offset(grow(q, 1), 2, 3)), (0, 0, 0))); L.alpha_composite(flat(down(q), (255, 127, 188)))
    m, base = shape('~ Is Paris Burning? ~', S, 25); w = down(put(m, 320 - m.width / Z / 2, 311.5 - base / Z)); L.alpha_composite(flat(w, WH))
    return L, down(out), w


def ribbon(im, M=(1, 0, 1, 0)):
    """takes the Japanese off the ribbon: each row has one colour"""
    ax, bx, ay, by = M; x0, x1, y0, y1 = round(152 * ax + bx), round(482 * ax + bx), round(289 * ay + by), round(319 * ay + by); a = np.array(im); a[y0:y1, x0:x1] = a[y0:y1, x0 - 1:x0]; im.paste(Image.fromarray(a))


def mapped(im, M, size):
    """picture of the title screen scaled by M = (ax, bx, ay, by)"""
    ax, bx, ay, by = M; big = im.resize((round(640 * ax * 4), round(480 * ay * 4)), Image.LANCZOS)
    return big.transform((size[0] * 4, size[1] * 4), Image.AFFINE, (1, 0, -bx * 4, 0, 1, -by * 4), Image.BICUBIC).resize(size, Image.BOX)


def area(P, M=(1, 0, 1, 0), size=FULL):
    m = Image.new('L', (size[0] * 4, size[1] * 4)); ax, bx, ay, by = M; ImageDraw.Draw(m).polygon([((x * ax + bx) * 4, (y * ay + by) * 4) for x, y in P], 255); return m.resize(size, Image.BOX)


@functools.partial(T.__setitem__, TITLE)
def _(im):
    r = 44, 142, 432, 294; m = np.asarray(area(OLD))[r[1]:r[3], r[0]:r[2]] > 100; old = im.copy()
    m |= np.asarray(area(WING + BLOB))[r[1]:r[3], r[0]:r[2]] > 0; fill(im, r, lambda a: m & ((a[..., 1] < 145) | (a.max(-1) < np.where(np.arange(r[0], r[2]) > 95, 200, 180)) | (a[..., 0] - a[..., 2] > 90)), 5)
    g = np.asarray(old.convert('RGB').crop((r[0], 0, r[2], 152))).astype(float); g -= np.asarray(old.convert('RGB').filter(ImageFilter.GaussianBlur(6)).crop((r[0], 0, r[2], 152))); g[:, 281:] = g[:, 280:280 - (g.shape[1] - 281):-1]
    b = np.array(im); k = (np.abs(b[r[1]:r[3], r[0]:r[2], :3].astype(int) - np.asarray(old)[r[1]:r[3], r[0]:r[2], :3]).sum(-1) > 0)[..., None]; b[r[1]:r[3], r[0]:r[2], :3] = (b[r[1]:r[3], r[0]:r[2], :3] + k * g.clip(-14, 14)).clip(0, 255)
    im.paste(Image.fromarray(b))        # grain of the paper from above, left of the wing
    im.paste(old, (0, 0), ImageChops.invert(area(OLD).filter(ImageFilter.MaxFilter(3)))); ribbon(im); im.alpha_composite(logo()[0])


def title(im):
    """the title screens of discs 2 and 3: same logo on another picture, so what is equal to disc 1 is logo"""
    r = 44, 142, 432, 294; old = im.copy(); cut = lambda a: np.asarray(a)[r[1]:r[3], r[0]:r[2]]; d = np.abs(np.asarray(im.convert('RGB')).astype(int) - np.asarray(Image.fromarray(original(TITLE)).convert('RGB'))).max(-1)
    m = wide(cut(d) < 14, 3) & (cut(area(OLD)) > 100) | (cut(area(WING + BLOB)) > 0); fill(im, r, lambda a: m, 4)
    g = np.asarray(old.convert('RGB')).astype(float); g = (g - np.asarray(old.convert('RGB').filter(ImageFilter.GaussianBlur(6))))[:152, r[0]:r[2]]; g[:, 281:] = g[:, 280:173:-1]; b = np.array(im)     # grain from above, left of the wing
    k = (np.abs(cut(b)[..., :3].astype(int) - cut(old)[..., :3]).sum(-1) > 0)[..., None]; b[r[1]:r[3], r[0]:r[2], :3] = (cut(b)[..., :3] + k * g.clip(-24, 24)).clip(0, 255); im.paste(Image.fromarray(b))
    im.paste(old, (0, 0), ImageChops.invert(area(OLD).filter(ImageFilter.MaxFilter(3)))); ribbon(im); im.alpha_composite(logo()[0])


for d in 's3d2', 's3d3': T[d + ':SYSLIST.AFS@a0800#0'] = title


@functools.partial(T.__setitem__, GLOW)
def _(im):
    _, sil, rib = logo(); white = Image.new('RGBA', FULL, WH + (255,)); ribbon(im); near = area(OLD).filter(ImageFilter.MaxFilter(5))
    t = np.asarray(Image.fromarray(original(TITLE)).convert('RGB')).astype(int); t = (np.abs(t - (255, 251, 246)).sum(-1) < 12) & (np.arange(640) < 430)      # wing and scrolls
    edge = wide(t, 9) & (np.asarray(area(WING).filter(ImageFilter.MaxFilter(7))) == 0); near.paste(0, (0, 0), Image.fromarray(edge)); round_ = sil.filter(ImageFilter.MaxFilter(13)); round_.paste(0, (395, 0, 640, 480))
    full = soft(ImageChops.lighter(near, round_), 1); sil = ImageChops.lighter(sil, area(WING)); im.paste(white, (0, 0), ImageChops.lighter(full, sil)); im.paste(white.crop((0, 0, 6, 17)), (283, 262))
    a = np.array(im); a[274:284, 118:288] = a[272:282, 322:323]; im.paste(Image.fromarray(a))        # upper edge of the ribbon
    for m, k, keep in (sil, .8, full), (rib, .9, Image.new('L', FULL, 255)):
        im.paste((186, 162, 150, 255), (0, 0), ImageChops.multiply(soft(ImageChops.offset(m.filter(ImageFilter.MaxFilter(5)), 1, 2), 2.6, k), keep)); im.paste(white, (0, 0), soft(m, .8))


def small(M):
    def op(im):
        a = im.getchannel('A'); hard = len(a.getcolors()) == 2; a.paste(0, (0, 0), area(OLD, M, im.size)); im.putalpha(a); ribbon(im, M); im.alpha_composite(mapped(logo()[0], M, im.size))
        if hard: im.putalpha(im.getchannel('A').point(lambda v: 255 if v > 110 else 0))
    return op


T['s3d1:ADVDATA/EYECATCH/EYEC_DTS01.CBD@4a9e0#2'] = small((.4504, -20.18, .4463, -29.81))
T[A3 % '4ba8008'] = small((.5183, 3.256, .475, 285.4))


# --- previews of the movies: the same letters on the small frames ----------------------------------------------------------------
Q = 's3d1:ADVDATA/APPEND/MOVIE_V.CBD@45fb8#%d'
FRAMES = [(n, x, y) for n in (11, 12, 13) for y in (0, 96) for x in (0, 128)][:-1]


@functools.cache
def stage():
    """the church window behind all titles, put together from the ten frames"""
    F = np.array([np.asarray(Image.fromarray(original(Q % n)).crop((x, y, x + 128, y + 96))) for n, x, y in FRAMES[1:]]).astype(float); a = np.median(F, 0)
    for y0, y1, x0, x1 in (25, 37, 44, 84), (40, 57, 6, 122):       # no frame shows these free of letters
        t = np.linspace(0, 1, y1 - y0 + 2)[1:-1, None, None]; u, v = np.median(F, 0)[[y0 - 1, y1], x0:x1]; a[y0:y1, x0:x1] = u * (1 - t) + v * t
    return Image.fromarray(a.astype('uint8'))


def frames(n):
    def op(im):
        for i, (m, x, y) in enumerate(FRAMES):
            if m != n: continue
            if i:
                im.paste(stage().crop((6, 25, 122, 58)), (x + 6, y + 25)); L = lettering(CARDS[i] if i != 1 else CARDS[1][:3] + ((214, 34, 62), (240, 90, 110), WH, WH))
                c = im.crop((x + 5, y + 5, x + 123, y + 90)); c.alpha_composite(mapped(L, (118 / 640, 0, 85 / 480, 0), c.size)); im.paste(c, (x + 5, y + 5))
            else:
                M = .2006, .1, .198, 6.1; r = 6, 26, 122, 64; c = im.crop((0, 0, 128, 96)); a = np.asarray(area(OLD, M, c.size))[r[1]:r[3], r[0]:r[2]] > 100; a &= wide(busy(c, 4, 12), 3)[r[1]:r[3], r[0]:r[2]]
                fill(c, r, lambda _: a, 1); ribbon(c, M); c.alpha_composite(mapped(logo()[0], M, c.size)); im.paste(c, (0, 0))
    return op


for n in 11, 12, 13: T[Q % n] = frames(n)
