"""Sakura Wars 4: the tile game Sakura Wars Jan. layout(GAME0.CSD) moves the pieces of "Match N" and "Round N" into English order"""
import functools, struct
import numpy as np
from PIL import ImageChops, ImageFilter
from sw3_gfx import *
from sw3_art_mini import BLACK, WHITE, inside, paint
from sw3_art_titles import Z, area, down, fitted, flat, grow, mapped, shape, soft, wide, put as big
import sw4_art_system as sw4

J = 's4:MINIGAME/'
GAME, WIN, MENU = J + 'GAME0.CSD@8ce4#%d', J + 'WIN0.CSD@11238#%d', J + 'MENU0.CSD@612c#%d'
old = functools.cache(lambda n: Image.fromarray(original(n)))


def put(n): return functools.partial(T.__setitem__, n)


def either(*H): return lambda a: functools.reduce(np.logical_or, [h(a) for h in H])


def closed(a):
    """letters with their dark outline: whatever the background does not reach"""
    m = Image.fromarray((np.pad(a.max(-1), 1, constant_values=255) >= 170).astype('uint8') * 255).copy(); ImageDraw.floodfill(m, (0, 0), 100); return np.asarray(m)[1:-1, 1:-1] != 100


def lamp(im, rect, hit, cx):
    """like inside, for letters on a soft oval light with its middle at x = cx: size and colours of the light are measured where no letter is"""
    a = np.array(im.crop(rect)); c = a[..., :3].astype(float); m = np.asarray(Image.fromarray((hit(c) * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5))) > 0; h, w = m.shape; y, x = np.mgrid[:h, :w]; best = None
    for cy in np.arange(h * .35, h * .66, 1):
        for A in range(60, 131, 5):
            for B in range(8, 27, 2):
                k = (np.sqrt(((x + rect[0] - cx) / A) ** 2 + ((y - cy) / B) ** 2) * 14).astype(int).clip(0, 40); n = np.maximum(np.bincount(k[~m], minlength=41), 1)
                p = np.stack([np.bincount(k[~m], c[~m][:, j], 41) / n for j in range(3)], 1); e = ((c - p[k])[~m] ** 2).sum()
                if best is None or e < best[0]: best = e, k, p, n
    _, k, p, n = best; full = np.flatnonzero(n > 3); p = np.stack([np.interp(range(41), full, p[full, j]) for j in range(3)], 1)
    soft = np.asarray(Image.fromarray(p[k].clip(0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1))).astype(float); d = (c - p[k])[~m]; d = d[np.abs(d).max(1) < 30]; g = d[np.random.default_rng(1).integers(0, len(d), (h, w // 3 + 1))].repeat(3, 1)[:, :w]
    a[m, :3] = (soft + g * .8).clip(0, 255)[m]; im.paste(Image.fromarray(a), rect[:2])


# --- the match ----------------------------------------------------------------------------------------------------------------
BROWN = 62, 22, 32
FRAME = {'gold': (0, 112, 224), 'blue': (128, 176, 248)}         # quarter of the frame in sheet 2, strip that closes the middle


def board(name):
    """middle of a frame as the game puts it together from one mirrored quarter: what lies behind a 216x64 word"""
    s = old(GAME % 2); x, y, m = FRAME[name]; q = Image.new('RGBA', (136, 64)); q.paste(s.crop((x, y, x + 128, y + 64))); q.paste(s.crop((m, 48, m + 8, 112)), (128, 0)); im = Image.new('RGBA', (272, 128))
    for f, g in ((lambda i: i, (0, 0)), (lambda i: i.transpose(0), (136, 0)), (lambda i: i.transpose(1), (0, 64)), (lambda i: i.transpose(3), (136, 64))): im.paste(f(q), g)
    return im.crop((30, 34, 246, 98))


@put(GAME % 0)
def _(im):
    blue = im.getpixel((157, 10))
    for x, y, y1 in (152, 6, 31), (192, 17, 42): im.paste(blue, (x + 5, y, x + 33, y1)); paint(im, (x + 3, y, x + 37, y1), 'Dealer', WHITE, shadow=(1, 1, (5, 40, 45)), font=R, size=13, sq=.72)
    inside(im, (24, 150, 82, 168), dark(200), 2); paint(im, (18, 146, 86, 171), 'Riichi', BROWN, font=R, size=17)
    for y, t, q in (180, 'Special Atk.', .8), (204, 'Hand List', .95): inside(im, (0, y, 72, y + 19), dark(200), 2); paint(im, (0, y - 2, 72, y + 20), t, BROWN, font=R, size=16, sq=q)
    inside(im, (4, 229, 57, 248), dark(200), 2); paint(im, (0, 227, 58, 249), 'Theme', BROWN, font=R, size=16)
    inside(im, (169, 80, 238, 95), dark(165), 1); paint(im, (166, 75, 240, 100), 'Riichi', (85, 65, 0), shadow=(1, 1, (255, 225, 90)), size=18)
    inside(im, (150, 164, 214, 189), either(light(150), dark(105), lambda a: a[..., 0] > 60), 2); paint(im, (148, 163, 216, 191), 'Theme', WHITE, shadow=(2, 1, (75, 45, 20)), size=19)


@put(GAME % 1)
def _(im):
    for y, b, t, c, ring, sh, z in ((0, 'gold', 'Riichi', [(240, 180, 0), (255, 200, 0), (255, 255, 0), (255, 255, 60), (255, 255, 0), (240, 170, 0)], (15, 45, 10), (190, 140, 50), 58), (64, None, 'Ron', [(230, 0, 90), (255, 40, 180), (205, 235, 255), (205, 235, 255), (255, 60, 190), (225, 0, 90)], (60, 0, 65), (70, 65, 60), 58),
                                    (128, None, 'Tsumo', [(20, 160, 255), (20, 170, 255), (50, 255, 240), (50, 245, 245), (20, 165, 255), (20, 160, 255)], (0, 40, 70), (150, 105, 65), 54), (192, 'blue', 'Drawn\u2009Round', [(195, 70, 255), (200, 100, 255), (165, 250, 255), (165, 240, 255), (200, 80, 255)], (55, 0, 105), (120, 75, 5), 34)):
        if b: im.paste(board(b), (0, y))
        else: clear(im, (0, y, 216, y + 64))
        paint(im, (2, y - 2, 212, y + 62), t, c, [(ring, 2 if z > 40 else 1.8)], shadow=(3, 3, sh), size=z, sq=1 if z > 40 else .88)


@put(GAME % 2)
def _(im):
    for y, t, c, e in (0, 'Tenpai', [(255, 100, 0), (255, 125, 20), (255, 240, 170)], (60, 0, 35)), (56, 'Noten', [(140, 160, 0), (170, 230, 0), (150, 255, 180)], (0, 0, 80)):
        lamp(im, (16, y + 10, 217, y + 55), closed, 129)
        paint(im, (36, y + 4, 221, y + 57), t, c, [(e, 2)], shadow=(1, 1, e), size=30)          # rows up to 16 are used again for the lower edge of the frame, which covers rows from 50 on


# --- match plates: the sheet is the same in WIN0.CSD ----------------------------------------------------------------------------
GREEN = 0, 45, 15
WORDS = {'Match': (0, 128, 128, 176), 'Round': (128, 128, 256, 176), 'Final Round': (0, 176, 224, 224)}         # in the empty half of sheet 3


def gold(m):
    """grainy yellow of the numbers, which stay"""
    a = np.asarray(old(GAME % 4).crop((104, 58, 136, 90)).convert('RGB')).reshape(-1, 3); a = a[(a[:, 0] > 200) & (a[:, 2] < 40)]; r = np.random.default_rng(1).integers(0, len(a), (m.height // 3 + 1, m.width // 3 + 1))
    return Image.fromarray(a[r]).resize((r.shape[1] * 3, r.shape[0] * 3), Image.BICUBIC).crop((0, 0, *m.size))


@put(GAME % 3)
def _(im):
    for t, (x0, y0, x1, y1) in WORDS.items(): paint(im, (x0 + 1, y0, x1 - 3, y1), t, gold, [(GREEN, 2)], shadow=(2, 2, (110, 100, 45)), font=S, size=37 if t[0] == 'F' else 46, sq=.94)


@put(GAME % 4)
def _(im):
    clear(im, (96, 48, 256, 96)); clear(im, (48, 96, 192, 144))         # the words are in sheet 3
    clear(im, (50, 144, 240, 190)); w = dict(shadow=(1, 1, (70, 60, 70)), glow=((255, 255, 215), 4, 2.4, 1), size=27)
    paint(im, (52, 146, 142, 186), 'Winner', [(225, 0, 160), (225, 0, 150), (240, 80, 90), (255, 185, 0)], sq=.84, **w); paint(im, (148, 146, 238, 186), 'Loser', [(170, 0, 190), (150, 0, 200), (70, 80, 230), (0, 175, 255)], sq=.95, **w)
    lamp(im, (54, 202, 240, 232), lambda a: a[..., 0] - a[..., 1] > 50, 161); paint(im, (80, 199, 239, 232), 'Results', (255, 30, 25), shadow=(1, 1, (110, 10, 10)), font=K, size=28)


def layout(d):
    """GAME0.CSD with the plates 'Match 1' .. 'Match 13', 'Round 1', 'Round 2', 'Final Round': word first, then the number"""
    d = bytearray(d); p, = struct.unpack_from('<I', d, 12); assert d[:4] == b'CSBD'
    for s in range(19, 35):
        a, c, _, t, n = struct.unpack_from('<5I', d, 8 + p + 20 * s); a, c, t = a + 8, c + 8, t + 8; assert d[a:a + 4] == b'NJSP' and d[c:c + 4] == b'NJCS'
        sheet = [struct.unpack_from('<I', d, t + 12 * i)[0] for i in range(n)]; Q = [a + 0x48 + 64 * i for i in range(struct.unpack_from('<I', d, a + 12)[0])]
        word, num = [], []
        for i, q in enumerate(Q):
            if sheet[struct.unpack_from('<H', d, q)[0]] == 4: (num if struct.unpack_from('<f', d, q + 12)[0] == 32 else word).append(i)
        num.sort(key=lambda i: struct.unpack_from('<f', d, Q[i] + 4)[0]); assert len(num) == (1 if s < 28 else 2 if s < 32 else 1 if s < 34 else 0) and word
        w = 'Match' if s < 32 else 'Round' if s < 34 else 'Final Round'; x0, y0, x1, y1 = WORDS[w]; x = -20 if len(num) == 1 else -32 if num else 0
        for i in word[1:]: struct.pack_into('<2f', d, Q[i] + 12, 0, 0)          # pieces no longer used
        q, k = Q[word[0]], sheet.index(3); struct.pack_into('<H', d, q, k); struct.pack_into('<4f', d, q + 4, x, 2, x1 - x0, y1 - y0); struct.pack_into('<4f', d, q + 48, x0 / 256, y0 / 256, x1 / 256, y1 / 256)
        v = c + 28 + 8 * word[0]; assert struct.unpack_from('<I', d, v)[0] == 0x21800000 | word[0]; struct.pack_into('<H', d, v + 6, k)         # the animation sets the sheet again
        X = [struct.unpack_from('<f', d, Q[i] + 4)[0] for i in num]
        for i, v in zip(num, X): struct.pack_into('<f', d, Q[i] + 4, x + (78 if s < 32 else 81) + v - X[0])
    return bytes(d)


# --- windows ------------------------------------------------------------------------------------------------------------------
INK, NAVY = (15, 85, 55), (16, 16, 90)


@put(WIN % 0)
def _(im):
    inside(im, (198, 65, 256, 86), dark(160), 2)            # half a word, hidden in the game
    for y, t, c, z in (136, 'Special Attacks', NAVY, 27), (176, 'How to Play', INK, 29), (216, 'Score Sheet', INK, 29):
        lamp(im, (64, y + 8, 256, y + 39), dark(165), 160); paint(im, (64, y + 5, 256, y + 38), t, c, font=K, size=z)


@put(WIN % 1)
def _(im):
    lamp(im, (60, 7, 164, 40), dark(165), 112); paint(im, (54, 5, 169, 38), 'Hand List', INK, font=K, size=26)
    inside(im, (174, 48, 224, 79), dark(165), 2)
    clear(im, (64, 97, 95, 122)); paint(im, (61, 96, 91, 121), 'New', (255, 0, 25), size=16, sq=.68)
    clear(im, (130, 98, 236, 142)); paint(im, (132, 100, 230, 138), 'Draw', [(0, 115, 150), (0, 130, 145), (10, 200, 90), (0, 255, 0)], shadow=(1, 1, (60, 70, 65)), glow=((255, 255, 215), 4, 2.4, 1), size=31)
    inside(im, (170, 219, 247, 247), either(lambda a: a[..., 0] - a[..., 1] > 45), 2); paint(im, (168, 217, 248, 248), 'Total', (255, 125, 90), [((115, 0, 0), 2)], size=24)


# --- menus --------------------------------------------------------------------------------------------------------------------
def head(im, t, r, c, hit, glow, size=31): inside(im, r, hit, 2); paint(im, (180, 46, 460, 100), t, c, glow=(glow, 3, 2.5, .9), font=S, size=size)


def keys(im):
    """the three buttons below Edit Tiles"""
    for x, t in (124, 'Reset'), (300, 'Hand List'), (476, 'Back'): inside(im, (x, 420, x + 70, 438), dark(200), 2); paint(im, (x - 1, 417, x + 73, 441), t, BROWN, font=R, size=17, sq=.88 if len(t) > 6 else 1)


def tiles(im): head(im, 'Edit Tiles', (244, 57, 404, 90), (210, 55, 15), lambda a: a[..., 0] > a[..., 1] + 5, (150, 225, 90), 35); keys(im)
def games(im): head(im, 'Game Menu', (236, 57, 404, 90), (85, 35, 0), dark(150), (255, 195, 0))
def rivals(im): head(im, 'Choose Opponent', (200, 57, 440, 90), (115, 15, 200), lambda a: a[..., 2] > a[..., 1] + 10, (255, 240, 60), 30)


@functools.cache
def edit():
    a, b = old(MENU % 10).copy(), old(MENU % 9).copy(); c = Image.new('RGBA', (640, 480)); c.paste(a); c.paste(b.crop((128, 0, 256, 224)), (512, 256)); c.paste(b.crop((0, 0, 128, 256)), (512, 0)); tiles(c)          # as on the screen
    a.paste(c.crop((0, 0, 512, 480))); b.paste(c.crop((512, 256, 640, 480)), (128, 0)); return a, b


T[MENU % 0] = games
T[MENU % 4] = rivals
T[MENU % 10] = lambda im: edit()[0]
T[MENU % 9] = lambda im: edit()[1]


# --- title: the logo of the main game (sw4_art_system.py), 10 lines lower and with "Jan" instead of the 4 ---------------------------------------------
# outlines of the letters with their shadow, four times enlarged, from (400, 60)
STROKES = [[(315, 135), (340, 112), (440, 122), (500, 165), (515, 215), (490, 250), (430, 240), (350, 180)], [(268, 225), (300, 200), (400, 220), (460, 265), (475, 305), (450, 340), (390, 335), (310, 270)],
           [(552, 125), (580, 108), (640, 104), (700, 125), (730, 165), (715, 205), (640, 222), (600, 205)], [(278, 392), (300, 370), (400, 370), (560, 300), (700, 195), (752, 222), (725, 310), (600, 415), (470, 485), (325, 490)],
           [(334, 500), (395, 468), (475, 468), (485, 492), (610, 492), (645, 545), (615, 608), (515, 622), (510, 692), (415, 700), (402, 570), (345, 540)], [(178, 582), (240, 572), (345, 605), (380, 660), (350, 722), (290, 712), (228, 660)],
           [(172, 805), (250, 795), (400, 745), (560, 630), (608, 650), (592, 735), (500, 825), (380, 885), (235, 908)]]
FOUR = [(550, 152), (680, 152), (690, 185), (600, 638), (672, 642), (668, 720), (645, 745), (566, 748), (556, 798), (622, 806), (618, 895), (595, 922), (280, 915), (268, 880), (285, 806), (362, 790), (392, 742), (185, 742), (128, 655)]
TM = [(625, 840), (745, 840), (745, 915), (625, 915)]
LEFT = [(40, 135), (448, 135), (448, 170), (446, 213), (455, 224), (455, 255), (420, 272), (420, 288), (40, 288)]          # logo without the number, above the ribbon


def covers(*P): return wide(functools.reduce(np.logical_or, [np.asarray(area([(400 + x / 4, 60 + y / 4) for x, y in p])) > 60 for p in P]), 9)


@put(J + 'E2MGTITL.ADC@0#0')
def _(im):
    low = (1, 0, 1, 10); jan = im.copy(); four = Image.new('RGBA', im.size); four.paste(old(sw4.TITLE).crop((0, 0, 640, 470)), (0, 10)); ours, theirs = covers(*STROKES), covers(FOUR, TM)
    im.paste(four, (0, 0), Image.fromarray(ours & ~theirs)); k = ours & theirs
    a = np.asarray(im.convert('RGB')).astype(int); u = k | wide((a.min(-1) < 178) | (a[..., 0] > a[..., 2] + 2), 5); bare = im.copy(); fill(bare, (400, 60, 620, 340), lambda _: u[60:340, 400:620], 0)          # swords must not run into the filling
    clean = jan.convert('RGB').crop((590, 225, 625, 270)); g = np.asarray(clean).astype(float) - np.asarray(clean.filter(ImageFilter.GaussianBlur(6))); a = np.array(bare); a[..., :3] = (a[..., :3] + np.tile(g, (11, 19, 1))[:480, :640]).clip(0, 255); bare = Image.fromarray(a)
    for P in [(440, 256), (477, 290), (458, 290), (421, 256)], [(505, 136), (565, 86), (545, 80), (500, 115)]: ImageDraw.Draw(bare).polygon(P, (157, 144, 151, 255))
    im.paste(bare, (0, 0), Image.fromarray(k))
    names = mapped(sw4.letters(), low, im.size); new = Image.new('RGBA', im.size); new.paste(Image.fromarray(english(sw4.TITLE)).crop((0, 0, 640, 470)), (0, 10))
    im.paste(new, (0, 0), ImageChops.lighter(area(LEFT), names.getchannel('A').point(lambda v: 255 if v else 0)))
    r = 405, 195, 480, 270; tip = np.asarray(area([(466, 206), (432, 206), (412, 230), (412, 262), (466, 262)])) > 0; k = tip | wide(np.asarray(names)[..., 3] > 0, 5); fill(im, r, lambda _: k[r[1]:r[3], r[0]:r[2]], 0)          # no 4: its left end goes, the letters come back
    k[:r[1]] = k[r[3]:] = False; k[:, :r[0]] = k[:, r[2]:] = False; back = im.copy(); back.alpha_composite(names); im.paste(back, (0, 0), Image.fromarray(k))
    im.paste(sw4.CREAM + (255,), tuple(v + 10 * (i % 2) for i, v in enumerate(sw4.RIBBON)))
    m, base = shape('~ Call Ron, Maiden ~', S, 27); im.alpha_composite(flat(down(big(m, 317 - m.width / Z / 2, 320 - base / Z)), sw4.ROSE))
    j = fitted('Jan', (448, 128, 594, 262)); lay = lambda m, c: im.alpha_composite(flat(m, c)); lay(soft(ImageChops.offset(down(grow(j, 5)), 4, 4), 2, .8), (40, 40, 50))
    for r, c, d in (6, (50, 50, 50), 0), (5.2, (250, 250, 250), 0), (3, (0, 0, 0), 0), (3, (0, 0, 0), 2): lay(down(ImageChops.offset(grow(j, r), d * Z, d * Z)), c)
    y, x = np.mgrid[:480, :640]; t = ((y - 140) / 110).clip(0, 1)[..., None]; c = np.array((150, 205, 255)) * (1 - t) + np.array((0, 105, 255)) * t; c += 28 * np.clip(np.sin(x / 23 + y / 7 + 1.6 * np.sin(x / 31)) * 3 - 2, 0, 1)[..., None]
    sea = Image.fromarray(c.clip(0, 255).astype('uint8')).convert('RGBA'); sea.putalpha(down(j)); im.alpha_composite(sea)


# --- pictures of the tutorial: the same windows as in the game, most of them pixel by pixel -------------------------------------------
CG = 's4:ADVDATA/CG_ALL1.DAT@%s#0'


def carry(im, name, dx, dy, box):
    """takes what is new inside box of a sheet to the same spot of a picture"""
    a, b = original(name), english(name); x0, y0, x1, y1 = box; k = (a != b).any(-1)[y0:y1, x0:x1]; im.paste(Image.fromarray(b).crop(box), (x0 + dx, y0 + dy), Image.fromarray(k))


def table(lit):
    def op(im):
        for dx, dy, b in (270, 294, (152, 0, 192, 48)), (362, 62, (145, 160, 219, 190)), (78, 246, (0, 180, 70, 200)), (214, 222, (0, 204, 70, 224)): carry(im, GAME % 0, dx, dy, b)
        if lit: inside(im, (358, 428, 416, 446), dark(190), 2); paint(im, (352, 424, 420, 449), 'Riichi', (125, 38, 22), font=R, size=17)
        else: carry(im, GAME % 0, 334, 278, (20, 146, 86, 172))
        inside(im, (483, 360, 530, 385), lambda a: a[..., 2] > a[..., 0] + 5, 2); paint(im, (485, 361, 560, 385), 'Ogami', (0, 95, 190), font=R, size=19, align='l')
        flat_ = G.mode(im, (474, 426, 500, 446)); im.paste(flat_, (505, 425, 585, 447)); paint(im, (474, 424, 616, 448), 'Round 1', (240, 240, 245), font=R, size=20)
    return op


T[CG % '7c64008'], T[CG % '7d9e008'] = table(False), table(True)


def hands(page, *L):
    def op(im):
        carry(im, WIN % 1, 170, 2, (50, 3, 170, 40)); im.paste(im.crop((410, 41, 532, 63)), (410, 17)); paint(im, (400, 16, 526, 40), 'Page %d / 22' % page, (135, 50, 65), font=R, size=19, align='r')
        for i, t in enumerate(L): y = round(54 + 88.1 * i); im.paste(im.crop((280, y - 14, 480, y + 13)), (48, y - 14)); paint(im, (49, y - 13, 300, y + 13), t, BLACK, font=R, size=21, align='l')
    return op


T[CG % '7c6c808'] = hands(1, 'Same Color x2', 'All One Color', 'Same Kind x2', 'Flush')
T[CG % '7cab808'] = hands(2, 'Minigame', 'Team Attack', 'Heroine Attack')
T[CG % '7d38008'] = hands(3, 'Play: All for Love', 'Play: Go West', 'Play: Wings', 'Play: Blue Bird')
T[CG % '7c9b008'] = lambda im: carry(im, WIN % 0, 82, -134, (64, 140, 256, 176))
T[CG % '7d26008'] = lambda im: carry(im, GAME % 0, -152, -72, (152, 72, 256, 104))
T[CG % '7deb008'] = rivals


def message(t):
    def op(im): tiles(im); inside(im, (45, 258, 602, 286), light(105), 2); paint(im, (40, 258, 600, 285), t, WHITE, font=R, size=20)
    return op


T[CG % '7ccd008'], T[CG % '7d59008'] = message('Choose which of the match tiles now in use to replace.'), message('Choose the tile to swap in.')


@put(CG % '7da6808')
def _(im):
    games(im); plate = old(MENU % 2).crop((0, 56, 245, 109))
    for i, t in enumerate(('Tournament', 'Free Match', 'How to Play', 'Hand List', 'Edit Tiles', 'Quit')): x, y = 64 + i % 2 * 268, (135, 214, 294)[i // 2]; im.alpha_composite(plate, (x, y)); paint(im, (x, y, x + 244, y + 52), t, BLACK, font=R, size=27)


def choose(t):
    def op(im): im.paste((0, 0, 0, 255), (70, 30, 600, 67)); paint(im, (60, 28, 580, 70), t, WHITE, font=R, size=34)
    return op


T[CG % '7e39808'], T[CG % '7e78008'] = choose('Choose your Capital Heroine.'), choose('Choose your Grand Heroine.')
