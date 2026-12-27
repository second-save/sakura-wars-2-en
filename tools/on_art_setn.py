"""Sakura Wars Online: title pictures, offline start screens, reports, shop, cards, buttons, bromides (files N to W and PAK).
pictures(read) -> {file name: new bytes}; run it: check sheets work/ons/setn-*.png (Japanese left, English right)"""
import functools, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import on_art_seta as M          # daifugo pictures that the Paris poker shares, and its lettering function
import on_pics, prs
from on_art_pvma import quilt
from kn_art_title import mask, over, fit, R, B, A, D
from sw3_art_titles import down, fitted, flat, grow, marble, put as place, shape, soft, wide, K, Z, FULL, BIG
from sw3_art_mini import inside
from og_art_album import grow as wider, heal
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WHITE, BLACK = (255, 255, 255), (0, 0, 0)


# --- places on the screen: the sprites of a file ---
def screens(name, d):
    """{place: [(picture key, screen box, picture box)]} of the sprite groups (NJSP) of a file; only pieces shown 1:1"""
    C = on_pics.chunks(d); B_ = [i for i, c in enumerate(C) if c[0] == b'BPV1']; S = [prs.unpack(d[p + 16:p + 8 + z]) if (C + [(b'',)])[i + 1][0] == b'CPRS' else d[p + 8:p + 8 + z] for i, (t, p, z) in enumerate(C) if t == b'CSBD']; P = on_pics.Pics(name, d).S; o = {}
    for s, x in enumerate(S):
        n, t = struct.unpack_from('<2I', x)
        for i in range(n):
            g, _, _, l, k = struct.unpack_from('<5I', x, t + 20 * i); L = [struct.unpack_from('<I', x, l + 12 * j)[0] for j in range(k)]; Q = o.setdefault((s, g), [])
            for q in range(struct.unpack_from('<I', x, g + 12)[0]):
                f, cx, cy, w, h = struct.unpack_from('<I4f', x, g + 72 + 64 * q); uv = struct.unpack_from('<4f', x, g + 72 + 64 * q + 48); key = '%d#%d' % (B_[min(s, len(B_) - 1)], L[f & 255]); H, W = P[key].shape[:2]
                b = [round(v * m) for v, m in zip(uv, (W, H, W, H))]
                if (b[2] - b[0], b[3] - b[1]) == (w, h): x0, y0 = round(cx - w / 2), round(cy - h / 2); Q.append((key, (x0, y0, x0 + b[2] - b[0], y0 + b[3] - b[1]), b))
    return o


class Screen:
    """one group put together, to be drawn on and cut again: with Screen(P, group) as a: ..."""
    def __init__(s, P, g, only=None): s.P, s.Q = P, [q for q in screens(P.name, P.d)[g] if only is None or q[0] in only]
    def __enter__(s):
        s.a = np.zeros((max(q[1][3] for q in s.Q), max(q[1][2] for q in s.Q), 4), np.uint8)
        for k, (x, y, X, Y), b in s.Q: s.a[y:Y, x:X] = s.P.S[k][b[1]:b[3], b[0]:b[2]]
        return s.a
    def __exit__(s, *_):
        for k, (x, y, X, Y), b in s.Q: s.P.S[k][b[1]:b[3], b[0]:b[2]] = s.a[y:Y, x:X]


# --- logo, in the measures of the start screen of the offline mode (SINGLE.CSD) ---
SAKURA, WARS = (56, 34, 257, 146), (268, 40, 465, 142)
WORD = {'Online': (206, 139, 540, 236), 'Offline': (206, 139, 540, 236)}
RED, VIOLET = lambda: marble((240, 22, 92), ((255, 118, 208), 19, 14, 5)), lambda: marble((112, 62, 200), ((66, 62, 184), -70, 13, 1.6), ((182, 122, 234), 60, 15, 1.5))


def silk(*stops, y0=139, y1=236):
    """bright horizontal bands from one colour to the next, with white streaks"""
    y, x = np.mgrid[:480, :640].astype(float); v = np.clip((y - y0) / (y1 - y0), 0, 1); c = np.dstack([np.interp(v, np.linspace(0, 1, len(stops)), [s[i] for s in stops]) for i in range(3)])
    w = np.sin(y / 4.6 + 1.5 * np.sin(x / 34) + x / 70) + .7 * np.sin(y / 9 - x / 50 + 1); w = np.clip(w - .75, 0, .7)[..., None]; return Image.fromarray((c + (255 - c) * w).clip(0, 255).astype('uint8')).convert('RGBA')


def lettering(parts, k=1., dx=0, dy=0):
    """parts = [(word, box, colours)] -> picture 640x480; k, dx, dy = the title screens are a little smaller"""
    L = Image.new('RGBA', FULL); P = [(fitted(t, tuple(round(v * k + (dx, dy)[i % 2]) for i, v in enumerate(b))), c) for t, b, c in parts]; out = functools.reduce(ImageChops.lighter, [grow(m, 4.4 * k) for m, _ in P])
    L.alpha_composite(flat(soft(ImageChops.offset(down(out), 3, 3), 1.6, .8), (40, 34, 44)))
    for m, c in P:
        for r, f in (4.4, (30, 30, 34)), (3.4, (232, 234, 236)), (1.9, (0, 0, 0)): L.alpha_composite(flat(down(grow(m, r * k)), f))
        c = c.copy(); c.putalpha(down(m)); L.alpha_composite(c)
    return L


def petal(L, x, y, k=1.):
    m = Image.new('L', BIG); q = [(3, 26), (3, 14), (9, 6), (16, 2), (19, 8), (27, 7), (26, 16), (19, 24), (11, 27)]; ImageDraw.Draw(m).polygon([((x + a * k) * Z, (y + b * k) * Z) for a, b in q], 255); m = m.filter(ImageFilter.GaussianBlur(3)).point(lambda v: 255 if v > 127 else 0)
    L.alpha_composite(flat(down(ImageChops.offset(grow(m, 1), 3, 4)), (20, 10, 30))); L.alpha_composite(flat(down(m), (255, 140, 200)))


# --- title pictures ---
TITLE = dict(k=1 / 1.1, dx=85 - 48 / 1.1, dy=72 - 24 / 1.1)          # from the measures above to the title screens
RIBBON = [(100, 283), (135, 294), (180, 297), (222, 284), (262, 274), (302, 277), (345, 291), (392, 299), (440, 297), (490, 287), (532, 278)]          # its middle line


def drawn(f):
    """what f(draw, scale) draws, smooth, as a mask"""
    m = Image.new('L', BIG); f(ImageDraw.Draw(m)); return m


def curve(P, n=12):
    """smooth line through the points (Catmull-Rom)"""
    P = np.array([P[0]] + list(P) + [P[-1]], float); o = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for t in np.arange(n) / n: o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(p) for p in o] + [tuple(P[-1])]


def ribbon(L, light, shade, edge):
    C = curve(RIBBON); h = 7.5; N = [(x, y - h) for x, y in C] + [(C[-1][0] - 7, C[-1][1] + 1)] + [(x, y + h) for x, y in C[::-1]] + [(C[0][0] + 7, C[0][1] - 1)]; up = lambda P: [(x * Z, y * Z) for x, y in P]
    m = drawn(lambda d: d.polygon(up(N), 255)); L.alpha_composite(flat(soft(ImageChops.offset(down(m), 2, 3), 1.5, .35), edge)); L.alpha_composite(flat(down(grow(m, 1)), edge)); L.alpha_composite(flat(down(m), light))
    s = drawn(lambda d: d.polygon(up([(x, y + 1) for x, y in C] + [(x, y + h) for x, y in C[::-1]]), 255)); L.alpha_composite(flat(ImageChops.multiply(down(m), soft(down(s), 2, .8)), shade))


def pulse(L, core, light, dark):
    """the line with the heartbeat"""
    P = [(85, 188), (150, 188), (157, 194), (162, 181), (169, 208), (175, 179), (182, 193), (188, 189), (540, 190)]; f = lambda w: drawn(lambda d: d.line([(x * Z, y * Z) for x, y in P], 255, round(w * Z), 'curve'))
    L.alpha_composite(flat(soft(ImageChops.offset(down(f(3.8)), 1, 2), 1, 1.2), dark)); L.alpha_composite(flat(down(f(3.4)), core)); L.alpha_composite(flat(down(f(1.2)), light))


def wing(im, old):
    """the wing of the Japanese picture; the part under its letters is filled up"""
    m = drawn(lambda d: d.polygon([(x * Z, y * Z) for x, y in curve([(332, 56), (346, 65), (372, 73), (392, 84), (404, 100), (420, 116), (440, 127), (462, 124), (480, 115), (490, 116), (500, 122), (520, 60), (400, 30), (340, 40), (331, 50)])], 255))
    o = np.asarray(old).astype(int); mint = np.abs(o[..., :3] - (230, 255, 240)).max(-1) < 9; x, y = np.meshgrid(range(640), range(480)); near = wide(mint & (y < 178), 9) & (y < 178) & ~((x < 468) & (y > 88) & (x + y < 588) & (y > 126 - (x - 398) * 1.0)); near[:, :326] = False
    fill = np.asarray(down(m)) / 255. * ((x < 486) & (y > 60)); a = np.asarray(im).copy().astype(float); edge = soft(down(grow(m, 2.4)), .9); e = np.asarray(edge) / 255. * ((x < 486) & (y > 60))
    a[..., :3] = a[..., :3] * (1 - e[..., None]) + np.array((92, 104, 172)) * e[..., None]; a[..., :3] = a[..., :3] * (1 - fill[..., None]) + np.array((230, 255, 240)) * fill[..., None]; keep = near & ~((x < 486) & (y > 80)); a[keep] = o[keep]
    return Image.fromarray(a.round().astype(np.uint8))


def title(P, back, paris):
    with Screen(P, next(iter(screens(P.name, P.d)))) as a:
        old = a.copy(); im = Image.fromarray(back).copy(); im = wing(im, old) if paris else flower(im, old)
        c = ((110, 215, 245), (235, 255, 255), (50, 80, 160)) if paris else ((255, 205, 40), (255, 245, 170), (120, 80, 130)); pulse(im, *c)
        im.alpha_composite(lettering([('Online', WORD['Online'], silk(*((110, 235, 185), (150, 245, 225), (0, 185, 220)) if paris else ((255, 190, 110), (255, 205, 190), (255, 100, 190))))], **TITLE)); im.alpha_composite(lettering([('Wars', WARS, VIOLET()), ('Sakura', SAKURA, RED())], **TITLE)); petal(im, 246, 78, .95)
        ribbon(im, *((215, 236, 252), (170, 196, 232), (120, 140, 190)) if paris else ((248, 222, 246), (222, 180, 226), (160, 120, 180)))
        t = '~ Elegant Days in Paris ~' if paris else '~ Long Days in the Imperial Capital ~'; b = np.asarray(im).copy(); s = (640, 480); z, xs = fit(t, 400, D, 27, .6)
        over(b, mask(s, t, 316, 296, D, z, xs, 2.2, 'c'), (245, 250, 255) if paris else (255, 246, 250)); over(b, mask(s, t, 316, 296, D, z, xs, 0, 'c'), (10, 82, 190) if paris else (214, 14, 70))
        over(b, mask(s, 'TM', 541, 255, D, 13, 1.15, .4), BLACK); a[:310] = b[:310]; a[..., 3] = old[..., 3]


def flower(im, old):
    """five times the petal at the top, the only one that is whole"""
    o = np.asarray(old).astype(int); x, y = np.meshgrid(range(640), range(480)); cx, cy = 474.5, 134.5; pink = (np.abs(o[..., :3] - (255, 168, 210)).max(-1) < 14) & (x > 448) & (x < 536) & (y < 121) & (np.hypot(x - cx, y - cy) > 14); m = Image.fromarray((pink * 255).astype('uint8')).resize(BIG, Image.BICUBIC)
    m = m.filter(ImageFilter.GaussianBlur(5)).point(lambda v: 255 if v > 127 else 0); L = [m.rotate(72 * i, Image.BICUBIC, center=(cx * Z, cy * Z)) for i in range(5)] + [drawn(lambda d: d.ellipse([(cx - 10) * Z, (cy - 10) * Z, (cx + 10) * Z, (cy + 10) * Z], 255))]; f = functools.reduce(ImageChops.lighter, L)
    im.alpha_composite(flat(down(ImageChops.offset(f, 5 * Z, 2 * Z)), (214, 190, 238))); im.alpha_composite(flat(down(f), (255, 168, 210))); return im


# --- lettering in the places of the sheets ---
T = {}          # 'FILE:key': function(picture)
SCREEN = {}     # 'FILE:offset of the sprite group': function(picture of the screen)
dark = lambda v: lambda a: a.max(-1) < v


def put(im, box, t, ink, z=16, font=B, **k):
    """nothing goes over the edge of the box; squeezed to 70 % at most, then smaller"""
    return M.put(im, box, t, ink, font=font, size=z, **{'least': .7} | k)


def clear(im, box): im.paste((0, 0, 0, 0), box)
def evenly(im, box, limit=26, light=0):
    """grounds that are the same all along a row: dots far from the usual colour of their row, and those beside them"""
    x, y, X, Y = box; a = np.array(im)
    for q in a[y:Y, x:X]: v, n = np.unique(q[p] if light and (p := q[:, 1] > light).any() else q, axis=0, return_counts=True); m = v[n.argmax()]; h = np.abs(q.astype(int) - m)[:, :3].max(1) > limit; h[1:] |= h[:-1].copy(); h[:-1] |= h[1:].copy(); q[h] = m
    im.paste(Image.fromarray(a))


def sheet(ink, cells, z=16, font=B, ground=clear, margin=1, **k):
    """cells = (box, text)"""
    def op(im):
        for b, t in cells: ground(im, b); x0, y0, x1, y1 = b; m = margin; put(im, (x0 + m, y0 + 1, x1 - m, y1 - 1), t, ink, z, font, **k)
    return op


def both(*F): return lambda im: [f(im) for f in F]


def grid(x0, x1, y, h, L): return [((x0, y + h * i, x1, y + h * i + h), t) for i, t in enumerate(L) if t]


# note book, room, times
T['NCSORT.CNK:0#4'] = sheet(BLACK, [((72, 68, 92, 85), 'cards')], 12, A, margin=0, least=.6)
T['NCSORT.CNK:0#6'] = sheet((68, 34, 34), [((69, 69, 127, 88), 'Copy'), ((69, 88, 127, 108), 'Move'), ((69, 108, 127, 128), 'Delete')], 18)
T['T_LIPS.CSX:3#0'] = sheet((255, 255, 0), [((5, 60, 35, 85), 'TIME'), ((64, 60, 94, 85), 'LEFT')], 13, ground=lambda im, b: im.paste(BLACK + (255,), b))
T['POPUP.CSD:2#2'] = both(sheet((34, 0, 34), [((0, 1, 128, 40), 'Connect and\ninvite a partner.')], 16, R), sheet((0, 17, 51), [((0, 41, 128, 80), 'Save your game\nand end the day.')], 16, R))
T['POPUP.CSD:2#4'] = both(sheet((51, 0, 0), [((0, 1, 128, 40), 'Redecorate\nyour room.')], 16, R), sheet((17, 34, 0), [((0, 40, 128, 64), 'Go out to town.')], 16, R), sheet((51, 0, 17), [((0, 64, 128, 104), 'Check and change\nyour settings.')], 16, R), sheet((51, 34, 0), [((0, 104, 128, 128), 'Change clothes.')], 16, R))
T['POPUP.CSD:2#3'] = sheet((255, 238, 187), [((0, 0, 64, 24), 'Toolbox'), ((64, 0, 128, 24), 'Door'), ((0, 24, 64, 48), 'Diary'), ((64, 24, 128, 48), 'Chest'), ((0, 48, 64, 72), 'Bed'), ((0, 72, 128, 96), 'Kinematron')], 18)


# offline mode: names
SHORT = [('Ayame', 'Kaede', 'Erica'), ('Oni-Oh', 'Kasumi', 'Leni'), ('Saki', 'Yuri', 'Orihime'), ('Salut', 'Tsubaki', 'Kohran'), ('Kyogoku', 'Ogami', 'Maria'), ('Satan', 'Hanabi', 'Kanna'), ('Tenkai', 'Lobelia', 'Sumire'), ('Cie', 'Coquelicot', 'Iris'), ('Mell', 'Glycine', 'Sakura'), ('Calmare', 'Kayama')]
EDGE = [((0, 72), (88, 160), (168, 240))] * 3 + [((0, 72), (88, 160), (168, 240))] * 2 + [((0, 72), (88, 160), (168, 256))] + [((0, 72), (80, 176), (184, 256)), ((0, 56), (64, 152), (160, 248)), ((0, 72), (80, 184), (184, 256)), ((0, 104), (120, 192))]
LONG = {'2#12': [(0, 160, 'Sakura Shinguji'), (0, 136, 'Sumire Kanzaki'), (0, 136, 'Kanna Kirishima'), (0, 184, 'Maria Tachibana'), (0, 256, 'Iris Chateaubriand'), (0, 160, 'Orihime Soletta'), (0, 248, 'Erica Fontaine'), (0, 256, 'Glycine Bleumer'), (0, 104, 'Coquelicot'), (0, 232, 'Lobelia Carlini')],
        '2#13': [(0, 128, 'Ichiro Ogami'), (0, 128, 'Yuri Sakakibara'), (0, 144, 'Kaede Fujieda'), (0, 144, 'Kasumi Fujii'), (0, 152, 'Mell Raison'), (0, 184, 'Cie Caprice'), (0, 128, 'Keigo Kyogoku'), (0, 184, 'Duke Calmare'), (0, 144, 'Ayame Fujieda')]}
RIGHT = {'2#12': [None, (136, 240, 'Kohran Li'), None, None, None, (160, 256, 'Tenkai'), None, None, (104, 248, 'Hanabi Kitaoji')], '2#13': [(128, 256, 'Yuichi Kayama'), (128, 224, 'Tsubaki Takamura'), (144, 248, 'Satan Aoi'), (144, 240, 'Oni-Oh'), (152, 240, 'Salut'), None, (128, 256, 'Saki Kageyama')]}


def name(im, box, t, bar):
    x0, y0, x1, y1 = box; im.paste(bar.resize((x1 - x0, 24), 0), (x0, y0)); b = lambda d: (x0 + 3 + d, y0 + 3 + d, x1 - 3 + d, y1 - 3 + d)
    for d, c in (1, (66, 60, 62)), (-1, (255, 252, 255)), (0, (123, 0, 0)): put(im, b(d), t, c, 20, least=.66, low=-1.5)


def names(S):
    """the bars are grey from top to bottom; a clean column of the short names gives the shades"""
    bar = Image.fromarray(S['2#8'][0:24, 78:79].copy()); o = {k: Image.fromarray(S[k].copy()) for k in ('2#8', '2#12', '2#13')}
    for i, (L, E) in enumerate(zip(SHORT, EDGE)):
        for t, (x0, x1) in zip(L, E): name(o['2#8'], (x0, 24 * i, x1, 24 * i + 24), t, bar)
    for k in LONG:
        for i, c in enumerate(LONG[k]): name(o[k], (c[0], 24 * i, c[1], 24 * i + 24), c[2], bar)
        for i, c in enumerate(RIGHT[k]):
            if c: name(o[k], (c[0], 24 * i, c[1], 24 * i + 24), c[2], bar)
    L = Image.new('RGBA', (264, 24)); name(L, (0, 0, 264, 24), 'Leni Milchstrasse', bar)          # in three pieces
    for x0, x1, at in (0, 96, (160, 0)), (96, 216, (136, 48)), (216, 264, (184, 72)): o['2#12'].paste(L.crop((x0, 0, x1, 24)), at)
    for k, im in o.items(): S[k][:] = np.asarray(im)


# offline mode: frames
@functools.partial(T.__setitem__, 'SINGLE.CSD:2#7')
def _(im):
    for y, x0, x1 in (48, 78, 210), (80, 86, 218):
        r = im.crop((70 if y < 60 else 219, y - 2, 71 if y < 60 else 220, y + 20)).resize((x1 - x0, 22), 0); im.paste(r, (x0, y - 2))
        for d, c in (-1, (255, 238, 190)), (1, (70, 40, 0)), (0, (136, 0, 0)): put(im, (x0 + d, y + d, x1 + d, y + 19 + d), 'Partner Select', c, 19)
    r = (201, 111, 240, 121); inside(im, r, lambda a: a.min(-1) > 60, 1); put(im, (200, 110, 240, 122), 'OK', (255, 250, 215), 15)


@functools.partial(T.__setitem__, 'SINGLE.CSD:2#9')
def _(im):
    r = (14, 10, 114, 30); a = np.array(im); a[10:30, 16:112] = a[10:30, 14:15]; im.paste(Image.fromarray(a))
    for d, c in (-1, (235, 225, 215)), (1, (40, 25, 25)), (0, (221, 17, 17)): put(im, (14 + d, 10 + d, 113 + d, 30 + d), 'Game Select', c, 18)
    W = Image.new('RGBA', (288, 88)); W.paste(im.crop((0, 72, 256, 160)), (0, 0)); W.paste(im.crop((0, 160, 32, 248)), (256, 0)); a = np.array(W)          # the window goes on in a second piece
    a[13:33, 20:270] = a[13:33, 15:16]; a[45:68, 20:270] = a[45:68, 15:16]; W = Image.fromarray(a); put(W, (30, 12, 258, 34), 'Koi-koi Play Mode', (170, 0, 0), 22); put(W, (22, 46, 108, 66), 'Normal', (85, 17, 17), 19); put(W, (128, 46, 266, 66), 'Pair Koi-koi', (85, 17, 17), 19)
    im.paste(W.crop((0, 0, 256, 88)), (0, 72)); im.paste(W.crop((256, 0, 288, 88)), (0, 160))
    sheet((85, 17, 17), [((64, 160, 160, 184), 'Koi-koi'), ((160, 160, 256, 184), 'Sp. Mahjong'), ((64, 184, 152, 208), 'Daifugo'), ((152, 184, 256, 208), 'Pair Koi-koi'), ((64, 208, 160, 232), 'Poker'), ((64, 232, 160, 256), 'Mahjong')], 17)(im)


T['SINGLE.CSD:2#11'] = T['PKDATA_PARI.CNK:0#0'] = lambda im: M.T['DFGDATA_PARI:2#0'](im)
T['PKDATA_PARI.CNK:0#8'] = lambda im: M.T['DFGDATA_PARI:2#8'](im)
T['PKDATA_PARI.CNK:0#9'] = lambda im: M.T['DFGDATA_PARI:2#10'](im)


def rounds(*plates):
    """poker in Paris: plates with the round, on a grey cloth"""
    def op(im):
        arc = im.crop((182, 142, 226, 163))          # the lettering of the upper plate lies on its frame, that of the lower one does not
        for y, t in plates:
            r = (0, y, 256, y + 128); a = np.array(im); q = a[r[1]:r[3], r[0]:r[2]]; F = Image.fromarray((q[..., 3] > 200).astype(np.uint8)).copy()
            for p in [(i, j) for i in (*range(14), *range(242, 256)) for j in range(128)] + [(i, j) for i in range(20, 236) for j in range(10)]:
                if F.getpixel(p) == 1: ImageDraw.floodfill(F, p, 2)          # the frame
            bad = wider((q[..., 3] != 170) | (q[..., :3].min(-1) < 172), 1); hit = bad & (wider(np.asarray(F) == 1, 3)) & (np.asarray(F) < 2)
            for X, Y, X1 in (18, 66, 238), (34, 42, 222), (48, 30, 208), (62, 24, 196), (84, 19, 180), (178, 21, 186), (190, 23, 210): hit[Y:118, X:X1] |= bad[Y:118, X:X1]
            off = bad & ~hit; off[:42, :52] = off[:42, 204:] = True; off &= ~hit; q[hit] = 0, 0, 0, 170; L = Image.fromarray(np.dstack([q[..., :3], np.where(off, 0, 170).astype(np.uint8)]))
            quilt(L, (0, 0, *L.size), dark(9), (0, 0, *L.size), 0, 9); q[hit] = np.asarray(L)[hit]; im.paste(Image.fromarray(a))          # the cloth is half transparent, the letters are not
            if t == 'Change': im.paste(arc, (182, 14))
            k = dict(font=B, shadow=(2, 3, (105, 105, 100)))
            put(im, (38, y + 21, 218, y + 68), t, [(80, 150, 0), (80, 150, 0), (125, 175, 80)], 56, rings=[(WHITE, 3.4)], **k); put(im, (38, y + 74, 218, y + 116), 'Round', (140, 100, 68), 46, rings=[(WHITE, 3)], **k)
    return op


T['PKDATA_PARI.CNK:0#5'], T['PKDATA_PARI.CNK:0#6'] = rounds((0, 'Change'), (128, 'Bet')), rounds((0, 'Throw'))


# results: names and moves
def outlined(ink): return dict(ink=ink, rings=[((34, 34, 34), 1.8)], font=B, z=15, low=-1.4)
GIRLS = [('Sakura', 'Hanabi'), ('Sumire', 'Kasumi'), ('Maria', 'Yuri'), ('Iris', 'Tsubaki'), ('Kohran', 'Mell'), ('Kanna', 'Cie'), ('Orihime', 'Kaede'), ('Leni', 'Saki'), ('Erica', 'Ayame'), ('Glycine', ''), ('Coquelicot', ''), ('Lobelia', '')]
T['STMDATA.CNK:0#1'] = sheet(cells=[c for i in (0, 1) for c in grid(128 * i, 128 * i + 128, 0, 20, [g[i] for g in GIRLS])], **outlined((255, 187, 238)))
T['STMDATA.CNK:0#2'] = sheet(cells=grid(0, 64, 0, 20, ['Ogami', 'Satan', 'Kyogoku', '', 'Salut']) + grid(64, 128, 0, 20, ['Kayama', 'Tenkai', 'Oni-Oh']) + [((0, 60, 128, 80), 'Calmare')], **outlined((153, 255, 221)))
MOVES = {3: ['Cherry Blossom Burst', 'Hundred Flowers', 'Blossoms in Full Glory', 'Butterfly Dance', 'Dance of the Undying Bird', 'Violet Immortal Iris', 'Snegurochka', 'Pikovaya Dama', 'Smertny Tanets', 'Hundred Fists', 'Sanchin Tensho', 'Seienchin', 'Iris Jardin', 'Iris Petit Jean-Paul'],
         4: ['Iris Adulte', 'Mini-Robos, attack!', 'Go, Mahjong Robo!', 'Ultimate: Red Dragon Fury', 'Quattro Stagioni', 'Viaggio Rose', 'Canzone', 'Das Rheingold', 'Siegfried', 'Götterdämmerung', 'Sacré des Lumières', 'Grâce au Ciel', 'Paradisiaque Porte', 'Grosse Vague'],
         5: ['Furie Neptune', 'Bleu Raz de Marée', 'Magique Bonbon', 'Magique Petit Chat', 'Levez le Rideau', 'Fiamma Unghia', 'Demone Falce', 'Combustione', 'Golden Boughs, Jade Leaves', 'Sirius Transformed', 'Bladeflash', 'Ah, the sea is nice...', 'Let\'s sing together!', 'Ah, I\'m so happy...'],
         7: ['Thanks, come again!', 'Overtime, please!', 'It\'s a secret!', 'Excuse me', 'Woo-hoo! Here I come!', 'Are you ready?', '100 years too early!!', 'Go to hell!', 'Begone, Fiend!', 'Châtiment de Dieu', 'Le Roi des Mouches', 'I\'ll spoil you', 'Demon Stars', 'Pull yourself together!'],
         6: ['Falling Blossoms, Crying Birds', 'Petals Adrift', 'Gordian Slash']}


def moves(S):
    clean = Image.fromarray(S['0#6'][54:72, :192].copy())
    for n, L in MOVES.items():
        im = Image.fromarray(S['0#%d' % n].copy())
        for i, t in enumerate(L): im.paste(clean, (0, 18 * i)); put(im, (14, 18 * i + 1, 178, 18 * i + 15), t, BLACK, 15, least=.74, low=-.7)
        if n == 6:
            for y, t in (96, 'Special LV1'), (120, 'Special LV2'), (144, 'Super'): im.paste((255, 255, 221, 255), (1, y + 5, 60, y + 18)); put(im, (2, y + 4, 60, y + 19), t, BLACK, 14)
        S['0#%d' % n][:] = np.asarray(im)


# park menu
GREEN, YELLOW = (8, 106, 74), (246, 213, 0)
def green(im, b): im.paste(GREEN + (255,), (b[0] + 2, b[1] + 6, b[2] - 2, b[3] - 6)); im.paste(GREEN + (255,), (b[0] + 4, b[1] + 3, b[2] - 4, b[3] - 3))
T['STMENU.CNK:1#1'] = sheet(YELLOW, [((64, 0, 128, 24), 'Send Note'), ((64, 24, 128, 48), 'Reply'), ((0, 48, 64, 72), 'Telegram'), ((64, 48, 128, 72), 'Delete')], 17, ground=lambda im, b: im.paste(GREEN + (255,), (b[0] + 1, b[1] + 3, b[2] - 1, b[3] - 3)), margin=2)
T['STMENU.CNK:1#2'] = sheet(YELLOW, [((0, 0, 64, 24), 'Yes'), ((0, 24, 64, 48), 'No')], 19, ground=green, margin=3)
T['STMENU.CNK:1#0'] = sheet(YELLOW, [((0, 128, 112, 176), 'Search'), ((112, 128, 224, 176), 'Telegram'), ((0, 176, 112, 224), 'Title Mark'), ((112, 176, 224, 224), 'Channel')], 27, ground=green, margin=5)
WORDS = ['Record', '@ Mail', 'Subname', 'Memo', 'Delete']
def tab(im, b): evenly(im, (b[0] + 5, b[1] + 1, b[2] - 5, b[3] - 1), 0)
T['STMENU.CNK:4#0'] = both(sheet((32, 24, 0), grid(0, 72, 0, 24, WORDS[:4]), 18, ground=tab, margin=5), sheet((164, 16, 16), [((0, 96, 72, 120), 'Delete')], 18, ground=tab, margin=5))
T['STMENU.CNK:4#1'] = both(sheet((156, 115, 82), grid(0, 72, 0, 24, WORDS[:4]), 18, ground=tab, margin=5), sheet((213, 164, 65), [((0, 96, 72, 120), 'Delete')], 18, ground=tab, margin=5))
T['STMENU.CNK:5#0'] = sheet((85, 17, 0), [((0, 99, 117, 119), 'Blocks left')], 18)


def times(im, box, hit, ink, rings=(), src=None, dy=0):
    quilt(im, box, hit, src or (box[0] - 30, box[1] - 12, box[2] + 1, box[3] + 12), 1); put(im, (box[0], box[1] + dy, box[2], box[3] + dy), 'times', ink, 13, rings=rings, least=.8)


T['STMENU.CNK:3#0'] = lambda im: (quilt(im, (201, 92, 227, 106), lambda a: a[..., 0] > a[..., 2] + 14, (150, 60, 228, 125), 1, 7), put(im, (201, 92, 228, 105), 'times', (75, 25, 0), 13))
T['STMENU.CNK:3#1'] = lambda im: (quilt(im, (196, 88, 228, 108), lambda a: (a[..., 2] > a[..., 1] + 6), (134, 82, 228, 112), 2, 7), put(im, (195, 91, 226, 106), 'times', (100, 0, 190), 14, rings=[((255, 245, 255), 1.4)]))
T['STMENU.CNK:3#2'] = lambda im: (quilt(im, (199, 88, 230, 108), lambda a: (a[..., 0] - a[..., 1] > 45) & (a[..., 2] > 85) | (a.min(-1) > 208), (160, 60, 229, 146), 2, 7), put(im, (196, 91, 226, 105), 'times', (230, 40, 110), 14, rings=[((255, 250, 225), 1.2)]))


@functools.partial(T.__setitem__, 'STMENU.CNK:3#3')
def _(im):
    a = np.array(im); a[9:23, 60:112] = a[9:23, 58:59]; a[82:110, 101:231] = WHITE + (255,); im.paste(Image.fromarray(a)); put(im, (62, 9, 200, 23), 'Employee ID', WHITE, 16, align='l'); put(im, (103, 81, 229, 91), 'This person is our employee.', (30, 30, 30), 11, A, least=.8); put(im, (196, 94, 228, 107), 'times', BLACK, 14)


T['STMENU.CNK:3#6'] = lambda im: (inside(im, (202, 91, 226, 105), lambda a: a.max(-1) < 100, 1), put(im, (201, 90, 227, 105), 'times', BLACK, 12))


# room tools, film list, places
@functools.partial(T.__setitem__, 'TOOLBOX.CSD:2#0')
def _(im):
    C, I = (255, 238, 187, 255), (119, 51, 17); L = Image.new('RGBA', (184, 40)); L.paste(im.crop((136, 176, 256, 216)), (0, 0)); L.paste(im.crop((0, 216, 64, 256)), (120, 0))          # this button lies in two pieces
    for p, r, t in (im, (143, 9, 219, 31), 'Display'), (im, (143, 49, 219, 71), 'Put Away'), (im, (70, 225, 250, 247), 'Stay up a little longer'), (L, (7, 9, 177, 31), 'Go to bed now'): p.paste(C, r); put(p, r, t, I, 19)
    im.paste(L.crop((0, 0, 120, 40)), (136, 176)); im.paste(L.crop((120, 0, 184, 40)), (0, 216)); a = np.array(im); a[150:169, 167:240] = a[150:169, 241:242]; im.paste(Image.fromarray(a)); put(im, (166, 150, 240, 169), 'Enlarge', I, 18)


NAMES = ['Sakura', 'Sumire', 'Maria', 'Kanna', 'Iris', 'Kohran', 'Orihime', 'Leni'], ['Erica', 'Glycine', 'Coquelicot', 'Lobelia', 'Hanabi', 'Ogami', 'Kayama', 'Tsubaki'], ['Yuri', 'Kasumi', 'Mell', 'Cie', 'Kaede', 'Tenkai', 'Satan', 'Kyogoku'], ['Calmare', 'Salut', 'Saki', 'Oni-Oh', 'Ayame', 'Yoneda', 'Grand Mère', '']


def cinema(S):
    clean = Image.fromarray(S['4#2'][224:256, 112:224].copy())
    for n, k in enumerate(('4#1', '4#2')):
        im = Image.fromarray(S[k].copy())
        for i in 0, 1:
            for j, t in enumerate(NAMES[2 * n + i]):
                if t: c = im.crop((112 * i, 32 * j, 112 * i + 112, 32 * j + 32)); m = Image.fromarray(wider(np.abs(np.asarray(c).astype(int) - np.asarray(clean))[..., :3].max(-1) > 34, 1)); im.paste(clean, (112 * i, 32 * j), m); put(im, (15 + 112 * i, 32 * j + 5, 98 + 112 * i, 32 * j + 27), t, (65, 44, 24), 20)
        S[k][:] = np.asarray(im)


@functools.partial(T.__setitem__, 'T_CINEMA.CBX:2#0')
def _(im):
    for i, (t, ink, d) in enumerate((('Start', (215, 200, 190), (45, 14, 14)), ('Start', WHITE, (150, 30, 0)), ('Finish', (190, 195, 205), (12, 18, 34)), ('Finish', WHITE, (0, 70, 140)))):
        r = (11, 24 * i + 1, 69, 24 * i + 23); inside(im, r, (lambda a: a.min(-1) > 60) if i % 2 == 0 else lambda a: a.min(-1) > (90 if i == 1 else 140) if i == 1 else a[..., 0] > 60, 2); put(im, r, t, ink, 19, shadow=(1, 1, d))


def places(cells):
    """plates on the map: place, game under it"""
    def op(im):
        for x, y, w, L, red in cells:
            evenly(im, (x + 12, y + 20, x + w - 14, y + 62), 12, 185); ink = (102, 0, 0); halo = [((255, 240, 205), 1.2)]
            for (dy, h, z), t, c in zip([(23, 38, 21)] if len(L) == 1 else [(22, 20, 19), (42, 18, 16)], L, (ink, (255, 0, 0) if red else (85, 10, 10))): put(im, (x + 11, y + dy, x + w - 13, y + dy + h), t, c, z if '\n' not in t else 17, rings=halo, least=.68, lead=1)
    return op


TWO = [('Eiffel Tower', 'Poker'), ('Arc de Triomphe', 'Daifugo')]
T['W_POPUP.CSD:2#0'] = places([(0, y, 136, [t], 0) for y, t in ((0, 'Grand Imperial\nTheater'), (80, 'Chat Noir'), (163, 'Grand Imperial\nTheater'), (251, 'Chat Noir'))] + [(136 * (1 + r), y, 136, TWO[i], r) for r in (0, 1) for i, y in ((0, 0), (1, 80), (0, 163), (1, 251))]
                              + [(0, 352, 128, ['My Room'], 0), (0, 432, 128, ['Central Park'], 0), (384, 339, 128, ['My Room'], 0), (384, 427, 128, ['Central Park'], 0)] + [(128 * (1 + r), y, 128, L, r) for r in (0, 1) for y, L in ((352, ('Asakusa', 'Hanafuda')), (432, ('Ueno', 'Mahjong')))])
T['W_POPUP.CSD:2#1'] = places([(128 * r, y, 128, L, r) for r in (0, 1) for y, L in ((3, ('Ueno', 'Mahjong')), (91, ('Asakusa', 'Hanafuda')))])


# reports and orders, shop
RANKS = ['Novice', 'Easy', 'Medium', 'Hard', 'Expert']
def ranks(im, x=104):
    a = np.array(im); p = a[2:158, x + 2:x + 54].reshape(-1, 4); p = p[(p[:, 0].astype(int) - p[:, 2] < 60) & (p[:, 1] > 195) & (p[:, 3] == 255)]; rnd = np.random.default_rng(1)          # speckled paper
    for i in range(5): y = 32 * i; h = a[y + 3:y + 29, x + 1:x + 55]; h[:] = p[rnd.integers(len(p), size=h.shape[:2])]
    im.paste(Image.fromarray(a))
    for i, t in enumerate(RANKS): put(im, (x + 3, 32 * i + 4, x + 53, 32 * i + 28), t, (136, 17, 0), 18, D)
T['T_GIRUDH.CSX:3#0'], T['T_GIRUDS.CSX:3#0'] = ranks, lambda im: ranks(im, 96)


def wipe(im, box, hit, src, grow=1, n=9):
    """ground with a pattern: like quilt, but from any other place src of the picture"""
    w, h = box[2] - box[0], box[3] - box[1]; g = max(grow, 1) + 6; L = Image.new('RGBA', (max(w, src[2] - src[0]), h + g + src[3] - src[1])); L.paste(im.crop(box), (0, 0)); L.paste(im.crop(src), (0, h + g)); quilt(L, (0, 0, w, h), hit, (0, 0, *L.size), grow, n); im.paste(L.crop((0, 0, w, h)), box)


def rub(im, box, hit, r=4):
    """paper: soft shade and grain"""
    a = np.array(im); x, y, X, Y = box; heal(a, box, wider(hit(a[y:Y, x:X, :3].astype(int)), 2), r); im.paste(Image.fromarray(a))


def redo(im, box, src): quilt(im, box, lambda a: a[..., 0] > -1, src, 0)


def blend(im, box):
    """brushed metal: from the row above to the row under the lettering"""
    x, y, X, Y = box; a = np.array(im); k = np.linspace(0, 1, Y - y)[:, None, None]; a[y:Y, x:X] = (a[y - 1, x:X] * (1 - k) + a[Y, x:X] * k).round(); im.paste(Image.fromarray(a))


def paper(title, sub, x, plate, metal):
    """x = where the lettering starts, plate = place of "Money", metal = its colours"""
    def op(im):
        paris = plate[4]
        if paris:
            for b, v in ((76, 112, 188, 151), 125), ((94, 166, 192, 188), 150), ((372, 166, 426, 188), 150): wipe(im, b, lambda a: a[..., 2] < v, (60, 345, 440, 408) if b[1] < 150 else (60, 200, 440, 320), 2, 11)
            put(im, (78, 113, 186, 150), title, (110, 60, 0), 34, D); put(im, (90, 167, 192, 187), sub, (150, 110, 0), 20, B); put(im, (364, 167, 434, 187), 'Reward', (150, 110, 0), 20, B)
        else:
            for b in (66, 106, 178, 144), (180, 106, 334, 146), (96, 164, 188, 192), (366, 164, 426, 192): rub(im, b, lambda a: (a[..., 2] < (165 if b[1] < 150 else 205)) | (a[..., 0] - a[..., 1] > 34))
            put(im, (70, 108, 172, 141), title, (48, 12, 4), 32, D); ink = (70, 32, 16)
            put(im, (184, 107, 332, 121), x, ink, 14, A); put(im, (184, 125, 246, 139), 'Until release:', ink, 14, A); L = Image.new('RGBA', (76 * 4, 24 * 4)); q = ImageDraw.Draw(L); q.rectangle((14, 14, 76 * 4 - 14, 24 * 4 - 14), None, (150, 24, 24, 255), 6); put(L, (24, 20, 76 * 4 - 24, 76), 'TOP SECRET', (150, 24, 24), 60, A, least=.7); L = L.rotate(3, Image.BICUBIC).resize((76, 24), Image.LANCZOS); im.alpha_composite(L, (250, 120))
            put(im, (96, 166, 190, 188), sub, (120, 40, 10), 21, D); put(im, (362, 166, 432, 188), 'Reward', (120, 40, 10), 21, D)
        r = plate[:4]; (blend if metal[3] else redo)(im, *metal[4:])
        for dx, dy, c in metal[0]: put(im, (r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy), 'Money', c, 23, metal[1])
        put(im, r, 'Money', metal[2], 23, metal[1])
    return op


HIT = lambda a: (a.max(-1) < 90) | (a.min(-1) > 150)
SCREEN['P_GIRUDH.CSX:0x1f0'] = paper('Report', 'Achieved', '', (505, 101, 590, 122, 1), ([(1, 2, (60, 10, 20))], B, [(205, 235, 240), (130, 185, 205)], 0, (506, 99, 592, 125), (497, 95, 604, 160)))
SCREEN['P_GIRUDS.CSX:0x1d0'] = paper('Orders', 'Order', '', (505, 114, 590, 135, 1), ([(1, 2, (15, 50, 45))], B, [(255, 235, 150), (225, 185, 95)], 1, (505, 111, 592, 138)))
SCREEN['T_GIRUDH.CSX:0x1f0'] = paper('Report', 'Achieved', 'To: Supreme Commander Yoneda', (505, 102, 592, 123, 0), ([(1, 1, (245, 175, 130))], B, (72, 10, 0), 0, (504, 99, 596, 126), (497, 95, 604, 160)))
SCREEN['T_GIRUDS.CSX:0x1d0'] = paper('Orders', 'Order', 'Authorized Personnel Only', (508, 112, 590, 135, 0), ([(1, 2, (45, 52, 50)), (-1, -1, (225, 235, 230))], B, (150, 162, 155), 1, (504, 111, 592, 136)))


def yesno(S):
    W = Image.new('RGBA', (184, 32)); W.paste(Image.fromarray(S['3#5'][96:128].copy()), (0, 0)); W.paste(Image.fromarray(S['3#5'][64:96, 72:128].copy()), (128, 0)); a = np.array(W)
    for x0, x1, at in (25, 74, 24), (102, 170, 101): a[4:28, x0:x1] = a[4:28, at:at + 1]
    W = Image.fromarray(a); put(W, (22, 5, 74, 27), 'Yes', (136, 0, 0), 20); put(W, (108, 5, 160, 27), 'No', (136, 0, 0), 20); a = np.asarray(W); S['3#5'][96:128] = a[:, :128]; S['3#5'][64:96, 72:128] = a[:, 128:]


@functools.partial(SCREEN.__setitem__, 'T_SHOPKAI.CSX:0x130')
def _(im):
    L = (((228, 82, 412, 108), "Today's Goods", 25, 0, (120, 80, 540, 109)), ((148, 115, 228, 141), 'Item', 22, 1, (60, 113, 360, 142)), ((366, 115, 446, 141), 'Price', 22, 1, (240, 113, 490, 142)), ((492, 115, 574, 141), 'Owned', 22, 1, (232, 113, 575, 142)), ((144, 404, 232, 430), 'Money', 23, 0, (120, 402, 250, 431)))
    for r, _, _, c, src in L:
        b = np.asarray(im)[r[1]:r[3], r[0]:r[2], :3].astype(int); e = wider((b[..., 1] > 135) | (b.max(-1) < 95) if c else (b[..., 1] > 88) | (b.max(-1) < 48), 3); quilt(im, r, lambda a: e, src, 0)
    for r, t, z, c, _ in L: sh = ((70, 15, 10), (80, 45, 20))[c]; put(im, r, t, ((255, 215, 190), (255, 245, 160))[c], z, rings=[(sh, .9)], shadow=(1, 2, sh))


# --- PAK files ---
@functools.partial(T.__setitem__, 'ADBALLOON.PAK:0#0')
def _(im):
    L = im.crop((68, 0, 96, 128)).rotate(90, expand=True)          # streamer, read from top to bottom
    L.paste(WHITE + (255,), (0, 7, 128, 27)); put(L, (3, 7, 125, 27), 'TOURNAMENT!', (75, 20, 170), 21); im.paste(L.rotate(-90, expand=True), (68, 0))


def diary(first, *cells):
    def op(im):
        for y0, y1, t in cells:
            z = 23 if y1 - y0 > 24 else 18; r = (24, y0, 232, y1) if first else (24, y0, 232, y1); inside(im, r, lambda a: (a.max(-1) < 212) | (a.min(-1) > 236), 3); put(im, (30, y0, 226, y1), t, (75, 24, 30), z, rings=[(WHITE, 2)] if z > 20 else ())
    return op


for e, m, y in (0, 'Contents', (68, 88)), (1, 'Menu', (68, 88)):
    T['DIARY.PAK:%d#4' % e] = diary(1, (*y, m), (111, 143, 'Settings'), (158, 191, 'VM Card Swap'), (206, 239, 'Edit Card File')); T['DIARY.PAK:%d#5' % e] = diary(0, (124, 158, 'Staff'), (174, 206, 'Minigame'))



# photos of the characters: number: (left edge of the name, English), a second line above = \\n; the crest left of the name stays
PHOTO = {0: (75, 'Sakura Shinguji'), 1: (81, 'Sakura Shinguji'), 4: (87, 'Kazuma Shinguji'), 5: (86, 'Wakana Shinguji'), 6: (88, 'T. Matsumoto'), 7: (126, 'Tsubaki'), 8: (123, 'Tsubaki'), 10: (84, 'Sumire Kanzaki'), 11: (88, 'Sumire Kanzaki'), 14: (104, 'Tadayoshi'), 15: (105, 'Shigeki'), 16: (104, 'Hinako'), 17: (91, 'Kasumi Fujii'), 18: (86, 'Kasumi Fujii'), 20: (140, 'Ayame'), 21: (47, 'Maria Tachibana'), 22: (51, 'Maria Tachibana'), 25: (140, 'Oni-Oh'), 26: (144, 'Oni-Oh'), 27: (87, 'Hanakoji'), 28: (105, 'Yamaguchi'),
         29: (60, 'Robert\nChateaubriand'), 30: (109, 'Yuri Sakakibara'), 31: (104, 'Yuri Sakakibara'), 33: (127, 'Miroku'), 34: (88, 'Kanna Kirishima'), 35: (93, 'Kanna Kirishima'), 38: (89, 'S. Yamazaki'), 39: (87, 'Kotone Seiryuin'), 40: (103, 'Onohiko Ota'), 41: (104, 'Kikunojo Oka'), 42: (140, 'Setsuna'), 43: (140, 'Rasetsu'), 44: (61, 'Marguerite\nChateaubriand'), 45: (111, 'Iris'), 46: (113, 'Iris'), 49: (42, 'Percy Howard'), 50: (158, 'Boar'), 51: (158, 'Deer'), 52: (156, 'Butterfly'), 53: (105, 'Ikki Yoneda'), 54: (109, 'Ikki Yoneda'), 55: (114, 'Kohran Li'), 56: (118, 'Kohran Li'), 59: (106, 'Miyata'),
         60: (104, 'Takuma'), 61: (122, 'Satan Aoi'), 62: (126, 'Satan Aoi'), 63: (85, 'Kaede Fujieda'), 64: (89, 'Kaede Fujieda'), 65: (69, 'Orihime Soletta'), 66: (71, 'Orihime Soletta'), 69: (103, 'Seiya Ogata'), 70: (42, 'Carino Soletta'), 71: (104, 'S. Amagasa'), 72: (104, 'Keigo Kyogoku'), 73: (109, 'Keigo Kyogoku'), 74: (67, 'Tsubomi Nonomura'), 75: (104, 'Saki Kageyama'), 76: (109, 'Saki Kageyama'), 77: (40, 'Leni\nMilchstrasse'), 78: (39, 'Leni\nMilchstrasse'), 81: (104, 'Makibishis'), 82: (42, 'Pompadour Chikamatsu'), 83: (140, 'Puppy'), 84: (122, 'Chibasuke'), 86: (104, 'Yuichi Kayama'), 87: (109, 'Yuichi Kayama'),
         90: (141, 'Kongo'), 91: (141, 'Suiko'), 92: (141, 'Kasha'), 93: (140, 'Mokujiki'), 94: (122, 'Tsuchigumo'), 95: (65, 'Erica\nFontaine'), 96: (69, 'Erica\nFontaine'), 99: (124, 'Ciseaux'), 100: (44, 'Cartella Tarn'), 101: (80, 'Count Riche'), 102: (91, 'Napoleon'), 103: (84, 'Mell Raison'), 104: (88, 'Mell Raison'), 106: (43, 'Jacques Donicourt'), 107: (63, 'Jim Evian'), 108: (73, 'Glycine\nBleumer'), 109: (75, 'Glycine\nBleumer'), 112: (49, 'Maurice Blanc'), 113: (49, 'Philippe de\nMalebranche'), 114: (42, 'Claude Garros'), 115: (58, 'Paul Moreau'), 116: (68, 'Cie Caprice'), 117: (72, 'Cie Caprice'), 119: (125, 'Leon'),
         120: (74, 'Miss Tarebou'), 121: (112, 'Coquelicot'), 122: (119, 'Coquelicot'), 125: (125, 'Laura'), 126: (96, 'Georges'), 127: (114, 'Dominique'), 128: (126, 'Eva'), 129: (100, 'Grand Mère'), 130: (102, 'Grand Mère'), 131: (129, 'Python'), 132: (100, 'Rene Renault'), 133: (91, 'Lobelia\nCarlini'), 134: (42, 'Lobelia Carlini'), 137: (123, 'Marc'), 138: (111, 'Leonard'), 139: (116, 'Colette'), 140: (110, 'Robert'), 141: (104, 'Sakomizu'), 142: (104, 'Nadel'), 143: (50, 'Laurent Laurence'), 144: (88, 'Hanabi Kitaoji'), 145: (93, 'Hanabi Kitaoji'), 148: (126, 'Henri'), 149: (109, 'Jules'),
         150: (44, 'Catherine Rosa'), 151: (79, 'Lucrezia'), 152: (82, 'Jean Leo'), 153: (42, 'Masque de Corbeau'), 154: (93, 'Daniel\nBelmondo'), 155: (105, 'Ichiro Ogami'), 156: (109, 'Ichiro Ogami'), 159: (140, 'Tenkai'), 160: (144, 'Tenkai'), 161: (88, 'Calmare'), 162: (93, 'Calmare'), 163: (130, 'Salut'), 164: (135, 'Salut'), 165: (87, 'Ayame Fujieda'), 166: (91, 'Ayame Fujieda')}
LOW = {1, 7, 11, 17, 22, 26, 30, 35, 46, 54, 56, 62, 64, 66, 73, 76, 78, 87, 96, 104, 109, 117, 122, 130, 134, 145, 156, 160, 162, 164, 166}          # no frame: name further down


def photo(im, n):
    """the name in the two colours of the old one; the ground under it comes from the dots around it"""
    x, t = PHOTO[n]; L = t.split('\n'); d = 7 if n in LOW else 0; X = 182 if d else 179; Y = 240 + d; y = Y - 20 * len(L); box = x, y, X, Y; p = np.asarray(im.crop(box))[..., :3].astype(int)
    v, c = np.unique(p.reshape(-1, 3), axis=0, return_counts=True); far = lambda a, b: np.abs(a - b).max(-1); best = 0; over_ = np.asarray(im.crop((x, y - 8, X, y - 3)))[..., :3].astype(int)
    for i in np.argsort(-c)[:24]:          # letters and outline: the two even colours that lie most often side by side
        a = far(p, v[i]) < 20; near = wider(a, 1) & ~a
        ground = 1 - min(.85, 2 * (far(over_, v[i]) < 14).mean())
        for j in np.argsort(-c)[:24]:
            b = far(p, v[j]) < 20; e = v[j].sum() - v[i].sum(); k = (near & b).sum() * e * (e > 150) * ground
            if k > best: best, ink, rim = k, v[i], v[j]
    g = 4; q = np.asarray(im.crop((x, y, X + 2, Y + 1)))[..., :3].astype(int); m = np.zeros((Y - y + 2 * g, X - x + 2 * g), bool); m[g:-g + 1, g:-g + 2] = far(q, ink) < 45; m = wider(m, 4); m[:, :2] = m[:, -2:] = m[:1] = False; m[-1:] &= d > 0
    h = 1 if d else g; m = m[:m.shape[0] - g + h]; u = (x - g, y - g, X + g, Y + h); a = np.asarray(im.crop(u)).copy(); a[m] = 1, 0, 1, 255; c = Image.fromarray(a); inside(c, (0, 0, *c.size), lambda q: (q == (1, 0, 1)).all(-1), 0); im.paste(c, u[:2])
    ink, rim = tuple(int(q) for q in ink), tuple(int(q) for q in rim); w = X - x
    for i, l in enumerate(L):
        f = B if ImageFont.truetype(B, 170).getlength(l) / 10 + 4 < w / .8 else A
        put(im, (x, y + 20 * i + 1, X, y + 20 * i + 18), l, ink, 17 if f == B else 19, f, rings=[(rim, 2)] + [(ink, .35)] * (f == A), align='l', least=.6, low=-.5)


def photos(P, first={}):
    for n in PHOTO:
        a = P.S['#%d' % n]
        if P.name == 'BROMIDE.PAK': im = Image.fromarray(a.copy()); photo(im, n); first[n] = np.asarray(im); a[:] = first[n]
        else: a[190:250, 34:188] = first[n][190:250, 34:188]


# --- files ---
SPECIAL = {'SINGLE.CSD': [names], 'STMDATA.CNK': [moves], 'T_CINEMA.CBX': [cinema]} | {f: [yesno] for f in ('P_GIRUDH.CSX', 'P_GIRUDS.CSX', 'T_GIRUDH.CSX', 'T_GIRUDS.CSX', 'T_SHOPKAI.CSX')}


def logos(P):
    """start screen: Sakura Wars and Online / Offline over each other, in the places of the Japanese"""
    a = lettering([('Wars', WARS, VIOLET()), ('Sakura', SAKURA, RED())], .96, 2, 1); petal(a, 222, 32); S = P.S
    def cut(im, k, L):
        b = np.asarray(im)
        for (x, y), r in L: S[k][r[1]:r[3], r[0]:r[2]] = b[y:y + r[3] - r[1], x:x + r[2] - r[0]]
    assert np.asarray(a)[152:, 136:, 3].max() < 40; cut(a, '2#4', [((48, 24), (0, 0, 88, 168)), ((136, 24), (88, 0, 256, 128)), ((304, 24), (88, 128, 256, 256))])
    for k, w, c in ('2#5', 'Online', ((255, 240, 110), (255, 205, 20), (255, 240, 150))), ('2#6', 'Offline', ((255, 150, 60), (255, 120, 40), (255, 225, 120))): cut(lettering([(w, WORD[w], silk(*c))], .96, 9, 4), k, [((182, 115), (0, 0, 256, 128)), ((438, 115), (0, 128, 120, 256))])


def pictures(read, only=''):
    F = sorted({k.split(':')[0] for k in list(T) + list(SCREEN)} | {'P_TITLE.CSD', 'T_TITLE.CSD'} | set(SPECIAL) | {'BROMIDE.PAK', 'BROMIDE_VQ.PAK'}); out = {}
    for f in F:
        if only not in f: continue
        P = on_pics.Pics(f, read(f))
        for k, op in T.items():
            if k.split(':')[0] == f: im = Image.fromarray(P.S[k.split(':')[1]].copy()); op(im); P.S[k.split(':')[1]][:] = np.asarray(im)
        for k, op in SCREEN.items():
            if k.split(':')[0] == f:
                with Screen(P, (0, int(k.split(':')[1], 16))) as a: im = Image.fromarray(a.copy()); op(im); a[:] = np.asarray(im)
        for op in SPECIAL.get(f, ()): op(P.S)
        if f[:7] == 'BROMIDE': photos(P)
        if f == 'SINGLE.CSD': logos(P)
        if f[1:] == '_TITLE.CSD':
            S = on_pics.Pics('SINGLE.CSD', read('SINGLE.CSD'))
            with Screen(S, list(screens(S.name, S.d))[f[0] == 'T']) as b: title(P, b.copy(), f[0] == 'P')
        out[f] = P.done()
    return out


if __name__ == '__main__':
    import ex; from gdi import Gdi
    g = Gdi(ex.disc('ont')); os.makedirs(ROOT + '/work/ons', exist_ok=True); only = sys.argv[1] if len(sys.argv) > 1 else ''
    for f, d in pictures(g.read, only).items():
        a, b = on_pics.Pics(f, g.read(f)).S, on_pics.Pics(f, d).S; n = 0
        for k in a:
            if np.array_equal(a[k], b[k]): continue
            n += 1; h, w = a[k].shape[:2]; z = 1 if w > 256 else 3 if w > 128 else 4; s = Image.new('RGB', (2 * w * z + 8, h * z), (90, 110, 140))
            for i, v in enumerate((a[k], b[k])): v = Image.fromarray(v).resize((w * z, h * z), 0); s.paste(v, (i * (w * z + 8), 0), v)
            s.save(ROOT + '/work/ons/setn-%s-%s.png' % (f.split('.')[0], k.replace('#', '_')))
        print(f, len(g.read(f)), '->', len(d), n, 'pictures')
