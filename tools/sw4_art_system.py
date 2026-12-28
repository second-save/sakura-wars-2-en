"""Sakura 4, system screens: title logo and menu, memory card screens, warnings, extras viewers, elevator, eyecatch menu, squad screen"""
import functools
import numpy as np
from PIL import ImageChops, ImageFilter
from sw3_gfx import *
from sw3_art_titles import BIG, FULL, Z, area, down, fitted, flat, grow, mapped, marble, put, shape, soft, up, wide
from sw3_art_viewer import bar

A, Y = 's4:ADVDATA/', 's4:SYSDATA/'
WHITE, BLACK = (255, 255, 255), (0, 0, 0)


def column(texts, r, step, ink, **k):
    """a clear sheet with one label below the other"""
    def op(im):
        clear(im, (0, 0) + im.size)
        for i, t in enumerate(texts): y = round(i * step); word(im, (r[0], r[1] + y, r[2], r[3] + y), t, ink, **k)
    return op


# --- logo ---------------------------------------------------------------------------------------------------------------------
TITLE = Y + 'TITLESEQ.CBD@d0e0#0'
LEFT = [(40, 125), (448, 125), (448, 160), (454, 178), (438, 203), (446, 206), (455, 214), (455, 233), (447, 234), (447, 246), (420, 262), (420, 278), (40, 278)]      # left of the 4, above the ribbon
FOUR = [(425, 232), (535, 92), (572, 92), (572, 286), (465, 286), (465, 236), (425, 236)]
RIBBON = 105, 286, 529, 316
CREAM, ROSE = (255, 238, 222), (232, 58, 108)


@functools.cache
def japanese():
    """mask of the Japanese letters with outline and shadow, and of the small orange "Sakura Wars\""""
    a = np.asarray(Image.fromarray(original(TITLE)).convert('RGB')).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]; box = np.asarray(area(LEFT)) > 100
    m = ((r > 170) & (g < 112) | (b > 130) & (b - g > 68) & (r < 205) | (a.max(-1) < 70)) & box; m |= np.asarray(area([(412, 154), (434, 152), (441, 158), (432, 178), (414, 182)])) > 0
    s = wide(m, 9); s |= np.roll(wide(m, 11), (4, 3), (0, 1)); s |= wide((r > 215) & (b < 125) & (r - b > 110) & box, 5)
    return Image.fromarray(((s & box) * 255).astype('uint8'))


@functools.cache
def behind():
    """swords and ribbon where the Japanese letters hid them"""
    L = Image.new('RGBA', BIG); d = ImageDraw.Draw(L); light, dark_ = (209, 197, 206, 255), (157, 144, 151, 255)
    for P, c in (([(359, 150), (376, 150), (412, 208), (446, 234), (460, 256), (440, 256), (424, 238), (390, 204)], dark_), ([(359, 150), (364, 150), (398, 206), (433, 238), (449, 256), (440, 256), (424, 238), (390, 204)], light),
                 ([(456, 134), (456, 157), (336, 232), (256, 279), (218, 279), (312, 228), (424, 152)], dark_), ([(456, 134), (456, 139), (430, 156), (320, 230), (237, 279), (218, 279), (312, 228)], light)): d.polygon(up(P), c)
    for P in ([(338, 250), (343, 236), (345, 208), (351, 190), (378, 176), (420, 176), (454, 166)], [(343, 251), (349, 238), (350, 208), (357, 192), (384, 181), (424, 181), (454, 171)], [(466, 233), (452, 243), (440, 256)]):
        d.line(up(P), (226, 112, 148, 255), 4 * Z, 'curve'); d.line(up(P), (250, 146, 170, 255), round(2.6 * Z), 'curve')
    four = Image.new('L', BIG); ImageDraw.Draw(four).polygon(up([(461, 189), (425.5, 225), (425.5, 230), (461, 230)]), 255)
    for r, c in (3.4, (50, 50, 50)), (2.6, (250, 250, 250)), (.8, (0, 0, 0)): L.alpha_composite(flat(grow(four, r), c))
    d.polygon(up([(461, 189.5), (426, 225), (461, 225)]), (10, 134, 250, 255))
    return down(L)


@functools.cache
def letters():
    """English letters and subtitle on a clear picture"""
    L = Image.new('RGBA', FULL)
    P = [(fitted('Wars', (257, 146, 442, 243)), marble((104, 60, 200), ((66, 62, 184), -70, 13, 1.6), ((182, 122, 234), 31, 11, 2.2))),
         (fitted('Sakura', (62, 148, 250, 262)), marble((248, 22, 92), ((255, 118, 208), 19, 14, 5)))]
    out = functools.reduce(ImageChops.lighter, [grow(m, 3.6) for m, _ in P]); L.alpha_composite(flat(soft(ImageChops.offset(down(out), 3, 3), 2, .8), (40, 40, 50)))
    for m, tex in P:
        for r, c in (3.6, (50, 50, 50)), (2.8, (226, 228, 226)), (1.6, (0, 0, 0)): L.alpha_composite(flat(down(grow(m, r)), c))
        tex.putalpha(down(m)); L.alpha_composite(tex)
    m, base = shape('~ Fall in Love, Maiden ~', S, 27); L.alpha_composite(flat(down(put(m, 317 - m.width / Z / 2, 310 - base / Z)), ROSE))
    return L


def logo(M=(1, 0, 1, 0), sat=None, grain=None):
    """sat = colour of swords, ribbons and petals that, like the banner and the 4, must not run into the filling (None: a white halo around the letters instead); grain = clean spot of the background"""
    def op(im):
        ax, bx, ay, by = M; old = im.copy(); m = mapped(flat(japanese(), WHITE), M, im.size).getchannel('A').point(lambda v: 255 if v > 60 else 0); m = m if ax == 1 else m.filter(ImageFilter.MaxFilter(3))
        m.paste(0, (0, round(278 * ay + by), im.width, im.height)); x0, y0, x1, y1 = m.getbbox(); a = np.asarray(im.convert('RGB')).astype(int); obj = sat and wide(np.ptp(a, -1) > sat, 3)
        if ax == 1: obj = wide((np.ptp(a, -1) > sat) | (a.min(-1) < 165) | (a[..., 2] - a[..., 0] < 4), 9)
        rest = mapped(flat(ImageChops.lighter(area([(72, 277), (565, 277), (565, 336), (72, 336)]), area(FOUR)), WHITE), M, im.size)       # the banner and the 4
        k = np.asarray(m) > 0; k = k | obj | (np.asarray(rest)[..., 3] > 20) if sat else k; fill(im, (0, 0) + im.size, lambda _: k, 0)
        if grain:
            w, h, lim = x1 - x0, y1 - y0, 14 if ax == 1 else 40; b = np.array(im); src = old.convert('RGB').crop(grain); g = np.asarray(src).astype(float) - np.asarray(src.filter(ImageFilter.GaussianBlur(6)))
            g = np.concatenate([g, g[::-1]] * 3)[:h]; g = np.concatenate([g, g[:, ::-1]] * 3, 1)[:, :w].clip(-lim, lim); b[y0:y1, x0:x1, :3] = (b[y0:y1, x0:x1, :3] + g).clip(0, 255); im.paste(Image.fromarray(b))
        if not sat: im.alpha_composite(flat(soft(mapped(letters(), M, im.size).getchannel('A').filter(ImageFilter.MaxFilter(5)), 1.2, 1.3), (255, 248, 246)))
        im.alpha_composite(mapped(behind(), M, im.size)); im.paste(old, (0, 0), ImageChops.invert(m if ax == 1 else m.filter(ImageFilter.GaussianBlur(.7))))
        x0, y0, x1, y1 = (round(v) for v in (RIBBON[0] * ax + bx, RIBBON[1] * ay + by, RIBBON[2] * ax + bx, RIBBON[3] * ay + by)); im.paste(CREAM + (255,), (x0, y0, x1, y1))
        im.alpha_composite(mapped(letters(), M, im.size)); im.putalpha(old.getchannel('A'))
    return op


T[TITLE] = logo(sat=62, grain=(40, 5, 448, 55))
T['s4:0GDTEX.PVR@10#0'] = logo((.2161, 61.9, .215, 158.13))
T[A + 'EYECATCH/EYEC_DTS00.CBD@3544c#0'] = logo((.3584, 12.95, .3612, 279.09), sat=26)
T[A + 'EYECATCH/EYEC_DTS01.CBD@4b71c#0'] = logo((.3591, 12.76, .3612, 279.09), sat=26)
T[A + 'EYECATCH/EYEC_DTS02.CBD@34c14#0'] = logo((.3581, 13, .3572, 280.21), sat=26)


# --- title menu: level lines; layout() turns the columns of the Japanese into rows ----------------------------------------------
MENU = ('New Game', 24), ('Continue', 24), ('Resume Battle', 24), ('Options', 24), ('A Long Day\nat the Theater', 48)       # text, height of its strip (120 wide)


@functools.partial(T.__setitem__, Y + 'TITLEMENU.CBD@0#2')
def _(im):
    clear(im, (0, 0, 122, 163))
    y = 0
    for t, h in MENU: word(im, (1, y, 120, y + h), t, WHITE, WHITE, .3, font=C, align='l', size=21 if h == 24 else 20, lead=1); y += h


def layout(d):
    """TITLEMENU.CBD: the last ten sprites are the five entries, each plain and lit (one quad: x, y = centre, w, h; u0 v0 u1 v1)"""
    d = bytearray(d); P = [m.start() + 72 for m in re.finditer(b'NJSP', d)][-10:]
    for i, (x, (t, h)) in enumerate(zip((404, 436, 468, 500, 532), MENU)):
        v = sum(k for _, k in MENU[:i])
        for q in P[2 * i:2 * i + 2]: assert struct.unpack_from('<f', d, q + 4)[0] == x; struct.pack_into('<4f', d, q + 4, 470, 216 + v * 1.17 + h / 2, 120, h); struct.pack_into('<4f', d, q + 48, 0, v / 256, 120 / 256, (v + h) / 256)
    return bytes(d)


T[A + 'EYECATCH/EYEC_DTS00.CBD@33864#0'] = column(['Save', 'Squad Status', 'Options', 'Return to Title', 'Resume Game'], (48, 43, 210, 73), 34.5, WHITE, size=23, font=K)


# --- memory card screens --------------------------------------------------------------------------------------------------------
@functools.partial(T.__setitem__, Y + 'SAVEMENU.CBD@0#4')
def _(im):
    fill(im, (120, 4, 144, 51), dark(75), 1); clear(im, (144, 4, 168, 51))
    for x, c in (120, (18, 20, 42)), (144, WHITE): word(im, (x, 16, x + 24, 40), 'Back', c, font=C, maxs=15)
    for x, y, r, t in ((20, 99.6, 15.4, 'From'), (60, 99.6, 15.4, 'From'), (20, 139.6, 15.4, 'To'), (60, 139.6, 15.4, 'To'), (18, 177.6, 13.6, 'From'), (54, 177.6, 13.6, 'From'), (18, 213.6, 13.6, 'To'), (54, 213.6, 13.6, 'To')):
        a = np.asarray(im.crop((int(x - r), int(y - r), int(x + r), int(y + r)))).reshape(-1, 4); o = a.astype(int).sum(-1); ink, back = (tuple(int(v) for v in a[i][:3]) for i in (o.argmax(), o.argmin()))
        for q, c in (r + 2.8, ink), (r, back):       # the tail of the Japanese letter ran into the ring
            m = Image.new('L', (im.width * 4, im.height * 4)); ImageDraw.Draw(m).ellipse([v * 4 for v in (x - q, y - q, x + q, y + q)], 255); im.paste(c + (255,), (0, 0), m.resize(im.size, Image.BOX))
        word(im, (round(x - r) - 2, round(y - r), round(x + r) + 2, round(y + r)), t, ink, font=B, size=(11 if r > 15 else 10) if t == 'From' else 18 if r > 15 else 16)


@functools.partial(T.__setitem__, Y + 'SYSSELECT.CBD@33b08#0')
def _(im):
    cream, brown = (255, 240, 200), (62, 20, 16)
    for r, t in (((314, 2, 467, 31), 'Start Game'), ((314, 37, 463, 84), 'Copy\nSystem File'), ((314, 89, 463, 136), 'Delete\nSystem File'), ((314, 138, 463, 187), 'Import Sakura\nWars Data'),
                 ((314, 190, 463, 239), 'Import Sakura\nWars 2 Data'), ((314, 242, 463, 291), 'Import Sakura\nWars 3 Data'), ((314, 302, 463, 334), 'Cancel'), ((313, 454, 460, 480), ''), ((172, 454, 460, 510), 'No Sakura Wars 4\nsystem file')):
        clear(im, r)
        if t: word(im, r, t, cream, font=S, size=23 if '\n' not in t else 19)
    clear(im, (313, 350, 426, 378)); word(im, (314, 350, 426, 378), 'Sakura Wars', brown, font=S, size=20)
    clear(im, (440, 384, 512, 404)); word(im, (440, 384, 512, 402), 'Updated', brown, font=S, size=17)
    bar(im, (181, 55, 254, 73)); word(im, (181, 55, 253, 73), 'Updated', brown, font=S, size=17)
    for r, t, z in ((52, 116, 260, 142), 'Cleared Characters', 21), ((325, 392, 427, 438), 'Cleared\nCharacters', 18): bar(im, r); word(im, r, t, brown, font=S, size=z)


def paper(im, r, hit, grow, src):
    """fill, with the grain of a clean part of the paper (src = picture of the same size) where something was filled"""
    old = np.asarray(im.crop(r)).astype(int); fill(im, r, hit, grow); a = np.array(im.crop(r)); src = src.convert('RGB'); g = np.asarray(src).astype(float) - np.asarray(src.filter(ImageFilter.GaussianBlur(4)))
    k = (np.abs(a.astype(int) - old).sum(-1) > 0)[..., None]; a[..., :3] = (a[..., :3] + k * g).clip(0, 255); im.paste(Image.fromarray(a), r[:2])


# --- warnings: a sheet holds the left half and the pieces laid over its mirrored copy ---------------------------------------------
RED, EDGE = (205, 58, 48), (72, 42, 40)


@functools.partial(T.__setitem__, Y + 'WARNING.CBD@0#0')
def _(im):
    L = Image.new('RGBA', (144, 35)); L.paste(im.crop((108, 12, 180, 47)), (0, 0)); L.paste(im.crop((184, 12, 256, 47)), (72, 0))        # between the lines of the frame
    paper(L, (8, 0, 136, 35), lambda a: (a[..., 0] - a[..., 1] > 70) | (a.max(-1) < 170), 2, im.crop((44, 80, 172, 115))); word(L, (2, 0, 142, 35), 'WARNING', RED, EDGE, 1.6, font=B, size=25)
    im.paste(L.crop((0, 0, 72, 35)), (108, 12)); im.paste(L.crop((72, 0, 144, 35)), (184, 12))


@functools.partial(T.__setitem__, Y + 'WARNING2.CBD@0#0')
def _(im): paper(im, (218, 48, 416, 112), lambda a: (a[..., 0] - a[..., 1] > 70) | (a.max(-1) < 150), 2, im.crop((120, 200, 318, 264))); word(im, (200, 50, 440, 112), 'WARNING', RED, EDGE, 2, font=B, size=42)


@functools.partial(T.__setitem__, Y + 'WARNING.CBD@1508c#0')
def _(im):
    L = Image.new('RGBA', (208, 56)); L.paste(im.crop((152, 456, 256, 512)), (0, 0)); L.paste(im.crop((152, 396, 256, 452)), (104, 0)); near_ = lambda a: (a[..., 2] - a[..., 1] > 8) | (a.max(-1) < 135) | (a.min(-1) > 185)
    paper(L, (6, 4, 202, 50), near_, 3, Image.fromarray(np.tile(np.asarray(im.crop((60, 110, 158, 156))), (1, 2, 1)))); [word(L, (0, 0, 208, 56), 'Options', c, c, w, font=B, size=34) for w, c in ((4.2, (40, 44, 110)), (3.2, (200, 228, 226)))]; word(L, (0, 0, 208, 56), 'Options', (16, 8, 84), (16, 8, 84), .6, font=B, size=34)
    im.paste(L.crop((0, 0, 104, 56)), (152, 456)); im.paste(L.crop((104, 0, 208, 56)), (152, 396))


# --- viewers of the extras -------------------------------------------------------------------------------------------------------
DEV = 'Now Developing'


@functools.partial(T.__setitem__, A + 'APPEND/EBG_V.CBD@0#0')
def _(im): paper(im, (196, 168, 444, 221), lambda a: a.max(-1) < 175, 3, im.crop((196, 5, 444, 58))); word(im, (196, 168, 444, 221), DEV, (72, 34, 34), shadow=(1, 1, (190, 140, 140)), font=K, size=34)


@functools.partial(T.__setitem__, A + 'APPEND/EBG_V.CBD@4fb58#0')
def _(im):
    k = dict(font=S, size=20, shadow=(1, 1, (44, 18, 10))); ink = (252, 240, 218); hit = lambda a: (a.min(-1) > 78) | (a.max(-1) < 60)
    L = Image.new('RGBA', (64, 30)); L.paste(im.crop((226, 50, 256, 80)), (0, 0)); L.paste(im.crop((0, 138, 34, 168)), (30, 0))
    fill(L, (1, 1, 63, 29), hit, 2); word(L, (0, 0, 62, 30), 'Back', ink, **k); im.paste(L.crop((0, 0, 30, 30)), (226, 50)); im.paste(L.crop((30, 0, 64, 30)), (0, 138))
    for r, t in ((40, 50, 90, 78), 'Prev'), ((123, 50, 174, 78), 'Next'), ((106, 138, 233, 166), 'Hide Menu'): fill(im, r, hit, 2); word(im, r, t, ink, **k)


@functools.partial(T.__setitem__, A + 'APPEND/MOVIE_V.CBD@0#0')
def _(im):
    for x in 115, 419:
        for y in 114, 291: bar(im, (x, y + 3, x + 106, y + 23)); word(im, (x, y + 1, x + 106, y + 25), DEV, (42, 8, 12), (42, 8, 12), .3, font=K, size=15)
    bar(im, (490, 404, 576, 434)); word(im, (482, 402, 578, 436), 'Back', (56, 12, 18), (56, 12, 18), .3, font=K, size=26)


@functools.partial(T.__setitem__, A + 'APPEND/MOVIE_V.CBD@481c8#0')
def _(im):
    fill(im, (59, 87, 166, 106), lambda a: a[..., 1] < 100, 1); bar(im, (34, 166, 116, 194))
    for r, z in ((59, 86, 165, 106), 15), ((34, 166, 116, 194), 26): word(im, r, DEV if z == 15 else 'Back', [(206, 0, 30), (120, 0, 16)], (150, 0, 20), .3, font=K, size=z)


def captions(*L):
    def op(im):
        for i, t in enumerate(L): y = 192 + i * 32; bar(im, (4, y, 252, y + 32)); word(im, (6, y, 250, y + 31), t, (66, 222, 104), font=S, maxs=22)
    return op


T[A + 'APPEND/MOVIE_V.CBD@481c8#1'], T[A + 'APPEND/MOVIE_V.CBD@481c8#2'] = captions('Koubu Type 2, Activate!', 'Paris Revue, Move Out!!'), captions('The Mikasa, Stolen.', 'Fall in Love, Maiden')


@functools.partial(T.__setitem__, A + 'APPEND/SOUND_V.CBD@0#0')
def _(im): bar(im, (482, 405, 555, 434)); word(im, (477, 401, 555, 435), 'Back', (26, 14, 92), (26, 14, 92), .4, font=K, size=26)


@functools.partial(T.__setitem__, A + 'APPEND/SOUND_V.CBD@a0520#1')
def _(im): bar(im, (9, 69, 83, 96)); word(im, (3, 64, 83, 97), 'Back', (62, 22, 214), (62, 22, 214), .4, font=K, size=26)


@functools.partial(T.__setitem__, A + 'APPEND/SOUND_V.CBD@a0520#2')
def _(im): clear(im, (0, 46, 256, 98)); [word(im, (2, y, 240, y + 24), t, BLACK, font=S, size=21, align='l') for y, t in ((50, 'Choose a song'), (74, 'to play.'))]


# --- adventure part --------------------------------------------------------------------------------------------------------------
def floors(v):
    def op(im):
        for i, t in enumerate(('1st Floor', 'Changing Room', 'Rose Division', 'Command Room', 'Hangar')):
            r = 25, i * 50 + 5, 149, i * 50 + 26; c = im.crop(r); fill(c, (0, 0) + c.size, dark(v), 1); im.paste(c, r[:2]); word(im, (16, r[1], 158, r[1] + 22), t, (20, 8, 0), font=R, size=18)
    return op


for n, v in enumerate((170, 72)): T[A + 'ELEVATOR.CSD@1258#%d' % n] = floors(v)


@functools.partial(T.__setitem__, A + 'CINEMA/ICT.CBD@0#1')
def _(im):
    green = (50, 188, 88)
    for r, t, z in ((25, 175, 184, 194), 'IMPERIAL COMBAT REVUE', 11), ((0, 240, 48, 256), 'Linking', 12), ((50, 240, 112, 256), 'Linked', 12): clear(im, r); word(im, r, t, green, WHITE, 1.6, font=B, size=z)


# --- squad screen ------------------------------------------------------------------------------------------------------------------
P, PINK, WINE = A + 'EYECATCH/TAIN_DTS.CBD@%s', (246, 98, 156), (84, 20, 48)


@functools.partial(T.__setitem__, P % '0#1')
def _(im):
    logo((.2469, 341.96, .2453, 70.24), sat=78, grain=(250, 84, 345, 150))(im); clear(im, (100, 0, 260, 72)); clear(im, (100, 0, 230, 142)); clear(im, (0, 90, 230, 256)); clear(im, (260, 8, 512, 69)); k = dict(stroke=WINE, sw=1.6, font=S, align='l')
    word(im, (110, 19, 252, 45), 'Ogami Combat Revue', PINK, **dict(k, align='c'))
    for x, y, t in ((108, 66, 'Erica'), (10, 91, 'Coquelicot'), (108, 91, 'Glycine'), (10, 117, 'Hanabi'), (108, 117, 'Lobelia'), (7, 149, 'Sakura'), (107, 149, 'Maria'), (7, 174, 'Sumire'), (107, 174, 'Iris'), (7, 199, 'Kohran'), (107, 199, 'Leni'), (7, 224, 'Kanna'), (107, 224, 'Orihime')):
        word(im, (x, y, x + 95, y + 24), t, PINK, size=17, **k)
    for i in range(13): x, y, h = ((481, 451, 419, 388, 357)[i // 2] if i < 10 else (328, 297, 267)[i - 10]), (13 if i % 2 == 0 or i > 9 else 40), 50 if i > 9 else 25; word(im, (x - 2, y, x + 27, y + h), str(i + 1), (180, 218, 58), (30, 50, 40), 1.8, font=S, size=22)


@functools.partial(T.__setitem__, P % '0#2')
def _(im): clear(im, (30, 100, 256, 155)); word(im, (32, 112, 224, 144), 'Ogami Combat Revue', PINK, WINE, 2, font=S)


D = '• %s Division'
for i, L in enumerate((['Flower', 'Crimson', 'Azure', 'Guardian', 'Battle', 'Capital', 'Paris'], ['Eastern', 'Grown-Up', 'Mini', 'Shining Star', 'Noble', 'Gold-Silver', 'Rival'], ['Cherry', 'Gourmet', 'Martial Way', 'Stylish', 'Gag', '~ Absolute Justice ~'])):
    T[P % '68bf8#%d' % i] = column([t if '~' in t else D % t for t in L], (0, 5, 256, 35), 35.6, PINK, stroke=WINE, sw=1.8, size=19, font=S)


def keys(b):
    """SYSTEMSEQ.BIN: the title menu now runs downwards, but only knows Left (0x08..) and Right (0x04..): Up (0x20..) and Down (0x10..) count as these, and no longer as keys of their own"""
    b = bytearray(b)
    for a, old, new in (0xb6b8, 0x20000000, 0), (0xb6c0, 0x10000000, 0), (0xb6c4, 0x08000000, 0x28000000), (0xb6c8, 0x04000000, 0x14000000):
        assert struct.unpack_from('<I', b, a)[0] == old; struct.pack_into('<I', b, a, new)
    return bytes(b)
