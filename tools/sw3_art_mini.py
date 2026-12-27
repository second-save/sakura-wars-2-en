"""Casino and the other minigames"""
import functools
import numpy as np
from PIL import ImageChops, ImageFilter
from sw3_gfx import *

M = 's3d1:MINIGAME/'
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
old = functools.cache(lambda n: Image.fromarray(original(M + n)))


def art(*N):
    """decorator: function(images) redraws one or more pictures that belong together"""
    def deco(f):
        @functools.cache
        def new(): I = [old(n).copy() for n in N]; f(*I); return I
        for i, n in enumerate(N): T[M + n] = lambda im, i=i: new()[i]
        return f
    return deco


def ramp(stops, m):
    """colours from top to bottom of the letters in mask m"""
    x0, y0, x1, y1 = m.getbbox(); s = np.array(stops, float); q = np.clip((np.arange(m.height) - y0) / max(1, y1 - 1 - y0), 0, 1) * (len(s) - 1)
    c = np.stack([np.interp(q, range(len(s)), s[:, i]) for i in range(3)], -1)[:, None].repeat(m.width, 1)
    return Image.fromarray(c.round().astype('uint8'))


def paint(im, rect, t, fill, rings=(), shadow=None, glow=None, size=None, sq=1, **k):
    """lettering: fill = colour, list of colours from top to bottom, or picture(mask); rings = outlines (colour, width), widest first; glow = (colour, width, blur, strength); sq = letters squeezed to that part of their width"""
    if sq != 1:
        w = round(im.width / sq); L = Image.new('RGBA', (w, im.height)); paint(L, (round(rect[0] / sq), rect[1], round(rect[2] / sq), rect[3]), t, fill, rings, shadow, glow, size, **k)
        im.alpha_composite(L.convert('RGBa').resize(im.size, Image.LANCZOS).convert('RGBA')); return
    k.setdefault('font', B); wide = max([w for _, w in rings], default=0); al = k.get('align', 'c')
    def mask(sw, dx=0, dy=0, z=None):
        L = Image.new('RGBA', im.size, (255, 255, 255, 0)); d = (wide - sw) * {'l': 1, 'r': -1, 'c': 0}[al]
        s = G.text(L, (round(rect[0] + dx + d), rect[1] + dy, round(rect[2] + dx + d), rect[3] + dy), t, WHITE, WHITE if sw else None, sw, hard=False, size=z, **k); return L.getchannel('A'), s
    size = size or mask(wide)[1]
    def lay(c, a): c = c.convert('RGBA') if isinstance(c, Image.Image) else Image.new('RGBA', im.size, c + (255,)); c.putalpha(a); im.alpha_composite(c)
    if glow: lay(glow[0], mask(glow[1], z=size)[0].filter(ImageFilter.GaussianBlur(glow[2])).point(lambda v: int(v * glow[3])))
    if shadow: lay(shadow[2], mask(wide, *shadow[:2], z=size)[0])
    for c, w in rings: lay(c, mask(w, z=size)[0])
    m = mask(0, z=size)[0]; lay(ramp(fill, m) if isinstance(fill, list) else fill(m) if callable(fill) else fill, m); return m


def smear(im, rect, x):
    """background that only changes from top to bottom: column x over rect"""
    x0, y0, x1, y1 = rect; im.paste(im.crop((x, y0, x + 1, y1)).resize((x1 - x0, y1 - y0)), rect)


def inside(im, rect, hit, grow=3):
    """like fill, but does not touch or look at anything outside rect (frames)"""
    c = im.crop(rect); fill(c, (0, 0, *c.size), hit, grow); im.paste(c, rect[:2])


def flat(im, rect): im.paste(G.mode(im, rect), rect)


# --- Blackjack, poker -----------------------------------------------------------------------------------------------------------
EDGE = [((25, 8, 12), 1.6)]


@art('MGBJ01.GRT@14#5')
def _(im):
    smear(im, (4, 92, 83, 116), 5); paint(im, (5, 91, 82, 115), 'Insurance', WHITE, [((20, 50, 50), 1.4)], font=C)
    flat(im, (19, 129, 98, 151)); paint(im, (18, 127, 98, 153), 'Dealer', [(255, 240, 170), (225, 170, 80)], [((50, 25, 10), 1.6)])


def plate(im, x, y, t, c, blank=[]):
    im.paste(old('MGBJ01.GRT@14#6').crop((128, 192, 256, 256)), (x, y))
    paint(im, (x + 13, y + 10, x + 115, y + 54), t, c, [((30, 12, 16), 1.7)], glow=(WHITE, 3.5, 2.6, .85), size=27 if len(t) < 8 else 23, sq=1 if len(t) < 8 else .76 if len(t) < 11 else .7)


@art('MGBJ01.GRT@14#6')
def _(im):
    for i, (t, c) in enumerate((('Hit!', (230, 80, 60)), ('Double!', (255, 160, 0)), ('Stand!', (215, 50, 75)), ('Split!', (185, 75, 215)), ('Insurance!', (110, 125, 225)),
                                ('Surrender...', (130, 105, 165)), ('Even Money!', (45, 150, 45)))): plate(im, i % 2 * 128, i // 2 * 64, t, c)


@art('MGPOK01.GRT@14#5')
def _(im): plate(im, 0, 0, 'Raise!', (225, 40, 45)); plate(im, 0, 64, 'Drop...', (25, 145, 35))
@art('MGPOK01.GRT@14#6')
def _(im): plate(im, 0, 0, 'Bet!', (240, 215, 0)); plate(im, 0, 64, 'Call!', (60, 110, 230))


def pills(im, x, y, w, h, step, texts):
    e = 3 if h > 30 else 0
    for i, t in enumerate(texts):
        r = x + e, y + e + i * step, x + w - e, y + h - e + i * step; c = G.mode(im, r); 
        if e: im.paste(c, (r[0], r[1] + 3, r[2], r[3] - 3)); im.paste(c, (r[0] + 3, r[1], r[2] - 3, r[3]))
        else: im.paste(c, r, im.crop(r).getchannel('A'))                    # no frame: all of the pill
        paint(im, (x + 2, r[1] - 3, x + w - 2, r[3] + 3), t, WHITE, EDGE, size=19, sq=1 if len(t) < 7 else .8 if len(t) < 10 else .7)


@art('MGBJ01.GRT@14#7')
def _(im):
    A = ['Bet', 'Hit', 'Stand', 'Insurance', 'Even Money']; D = ['Double', 'Split', 'Surrender']
    pills(im, 0, 0, 80, 29, 32, A + D); pills(im, 80, 0, 80, 29, 32, ['Cancel']); pills(im, 81, 33, 85, 33, 40, A); pills(im, 168, 0, 85, 33, 40, D + ['Cancel'])


@art('MGPOK01.GRT@14#7')
def _(im):
    A = ['Bet', 'Call', 'Raise', 'Change', 'Drop']; pills(im, 0, 0, 90, 29, 29, A); pills(im, 97, 0, 94, 35, 35, A)


# --- casino floor -----------------------------------------------------------------------------------------------------------------
@art('MGCS_00.GRT@1c#9')
def _(im):
    felt = np.asarray(old('MGCS_00.GRT@1c#10').crop((18, 6, 126, 32)).convert('RGB')).astype(float); tone = np.median(np.asarray(im.crop((8, 160, 20, 170)).convert('RGB')), (0, 1))
    felt = Image.fromarray((felt * tone / felt.mean((0, 1))).clip(0, 255).astype('uint8')).convert('RGBA')
    big = Image.new('RGBA', (176, 38)); big.paste(im.crop((144, 0, 256, 38))); big.paste(im.crop((144, 96, 176, 134)), (112, 0))
    def pill(p, x, y, t):
        for a in (6, 30): p.paste(felt.crop((0, 4, 106, 22)), (x + a, y + 10))
        p.paste(felt, (x + 18, y + 6)); paint(p, (x + 5, y + 3, x + 139, y + 35), t, WHITE, [((10, 70, 20), 1.2)], font=R, size=22, sq=.85 if len(t) > 11 else 1)
    for y, t in (0, 'Poker'), (48, 'Blackjack'), (96, 'Slot Machine'), (144, 'Roulette'), (192, 'Entrance'): pill(im, 0, y, t)
    side = Image.new('RGBA', (176, 38)); side.paste(im.crop((144, 48, 256, 86))); side.paste(im.crop((144, 144, 176, 182)), (112, 0))
    for y, p, t in (0, big, 'Prize Exchange'), (48, side, 'Salon'):
        pill(p, 0, 0, t); im.paste(p.crop((0, 0, 112, 38)), (144, y)); im.paste(p.crop((112, 0, 144, 38)), (144, y + 96))


def legend(im, *L, **k):
    """white words behind the colon of a button legend"""
    k = dict(font=R, align='l') | k
    for r, t in L: clear(im, r); paint(im, r, t, WHITE, **k)


@art('MGCS_00.GRT@1c#10')
def _(im): legend(im, ((38, 88, 79, 111), 'OK'), ((120, 88, 204, 111), 'Cancel'), ((38, 112, 111, 136), 'Records'), ((155, 112, 240, 136), 'Exit Casino'), size=16)


BLUE = (15, 30, 165)
def header(cut):
    """one title over two pictures: cut = (box in the left picture, box in the right one)"""
    def deco(f):
        def g(a, b): p, q = cut; c = Image.new('RGBA', (p[2] - p[0] + q[2] - q[0], p[3] - p[1])); c.paste(a.crop(p)); c.paste(b.crop(q), (p[2] - p[0], 0)); f(c); a.paste(c.crop((0, 0, p[2] - p[0], c.height)), p[:2]); b.paste(c.crop((p[2] - p[0], 0, *c.size)), q[:2])
        return g
    return deco


def title(t, fill_, ring, hit, x=30, mid=147, rules=False, **k):
    """c = the left picture from (64, 40) with the right one behind it"""
    @header(((64, 40, 256, 184), (0, 40, 96, 184)))
    def op(c):
        inside(c, (x, 2, 283, 54), hit); paint(c, (mid - 124, 0, mid + 124, 54), t, fill_, ring, **dict(size=38) | k)
        if rules: fill(c, (98, 98, 222, 138), near(BLUE, d=170), 3); paint(c, (98, 97, 214, 138), 'Rules', BLUE, [(WHITE, 2.5)], size=30)
    return op


near = G.near
RING = [(WHITE, 3)]
BJ = dict(t='Blackjack', fill_=(110, 48, 20), ring=RING, hit=near((110, 48, 20), (15, 40, 150), (10, 50, 120), d=150))
for a, b in ('MGCS_00.GRT@1c#14', 'MGCS_00.GRT@1c#17'), ('MGMENUBJ.GRT@18#9', 'MGMENUBJ.GRT@18#4'): art(a, b)(title(**BJ, rules=True))
art('MGMENUPOK.GRT@18#9', 'MGMENUPOK.GRT@18#4')(title('Poker', (58, 0, 170), RING, near((58, 0, 170), (100, 0, 0), d=130), rules=True))


@art('MGCS_00.GRT@1c#23')
def _(im):
    c = Image.new('RGBA', (344, 58)); c.paste(im.crop((0, 76, 256, 134))); c.paste(im.crop((0, 148, 88, 206)), (256, 0)); inside(c, (90, 6, 333, 58), BJ['hit'])
    paint(c, (92, 4, 320, 57), 'Blackjack', BJ['fill_'], RING, size=38); im.paste(c.crop((0, 0, 256, 58)), (0, 76)); im.paste(c.crop((256, 0, 344, 58)), (0, 148))
    sand = im.crop((84, 38, 180, 62))
    for q, t in ((97, 146, 199, 170), 'Records'), ((1, 218, 191, 242), 'Select Character'):
        for x in range(q[0], q[2], 96): im.paste(sand.crop((0, 0, min(96, q[2] - x), 24)), (x, q[1]))
        paint(im, q, t, (153, 102, 51), size=22, sq=.9)
    clear(im, (96, 192, 225, 216)); clear(im, (194, 192, 225, 222))
    for x, w, t in (96, 24, 'W'), (134, 23, 'L'), (158, 24, 'Win'), (195, 24, '%'): paint(im, (x, 191, x + w, 215), t, (153, 102, 51), size=20, sq=.6 if t == 'Win' else .85 if t == '%' else 1)


@art('MGCS_00.GRT@1c#24')
def _(im):
    for y, t, f, q in (2, 'Poker', (58, 0, 170), (100, 0, 0)), (58, 'Roulette', (68, 48, 20), (200, 20, 10)), (114, 'Slot Machine', (140, 0, 140), (0, 70, 140)):
        inside(im, (36, y, 256, y + 52), near(f, q, d=130)); paint(im, (36, y - 1, 252, y + 53), t, f, RING, size=39 if t != 'Slot Machine' else 34, sq=1 if t != 'Slot Machine' else .9)


@art('MGCS_00.GRT@1c#25')
def _(im):
    for y, t, f in (0, 'Salon', (165, 30, 205)), (40, 'Prize Exchange', (0, 225, 20)):
        smear(im, (32, y + 6, 168, y + 34), 28); paint(im, (18, y + 4, 182, y + 36), t, [f, f, WHITE, f, f], size=24 if y == 0 else 21)


# --- menus of the minigames ---------------------------------------------------------------------------------------------------------
@art('MGMENUBJ.GRT@18#0')
def _(im):
    clear(im, (0, 120, 256, 153))
    for x, w, t in (1, 127, 'Rankings'), (129, 126, 'Clear Record'): paint(im, (x, 121, x + w, 158), t, [(100, 235, 235), (190, 245, 160), (225, 250, 140), (100, 235, 235)], [((90, 65, 45), 2)], size=23, sq=1 if x == 1 else .78)


@art('MGMENUBJ.GRT@18#6')
def _(im):
    for i, (t, c) in enumerate((('Back', (225, 20, 130)), ('Next', (0, 110, 215)), ('End', (25, 45, 215)), ('Back', (125, 0, 30)), ('Next', (0, 25, 115)), ('End', (0, 0, 95)))):
        x, y = (57, 96) if i == 5 else (0, i * 24); fill(im, (x + 4, y + 3, x + 52, y + 20), near(c, d=230), 1); paint(im, (x + 2, y, x + 54, y + 23), t, c, [(WHITE, 1)] if i < 3 else [], font=S, size=20)


NAMES = {'ERK': 'Habit and Gun', 'GRI': 'Pathfinder', 'HAN': "Arrow's Mark", 'KOK': 'Crazy Rally', 'ROB': 'Future Lock'}
def game(n, *a, **k): art('MGMENU%s.GRT@18#9' % n, 'MGMENU%s.GRT@18#4' % n)(title(NAMES[n], *a, **k))


game('ERK', (250, 225, 10), [((95, 20, 40), 2.6)], near((250, 225, 10), (10, 50, 70), (110, 20, 40), d=150), size=33)
game('GRI', (120, 45, 15), RING, near((120, 45, 15), (0, 70, 40), d=150))
game('HAN', (70, 20, 15), RING, near((70, 20, 15), (130, 0, 10), d=150))
game('KOK', (220, 30, 20), RING, near((220, 30, 20), (40, 90, 30), d=150))
game('ROB', (75, 45, 20), RING, near((75, 45, 20), (0, 20, 90), d=130))


# --- scores -------------------------------------------------------------------------------------------------------------------------
@art('MGERK.GRT@4cfa0#0')
def _(im):
    clear(im, (146, 72, 236, 97)); im.paste((221, 255, 238, 255), (144, 95, 236, 97)); im.paste((221, 255, 238, 255), (236, 81, 240, 97))
    paint(im, (146, 66, 238, 100), 'Special', (170, 240, 255), [((221, 255, 238), 4.4), ((25, 5, 85), 3)], font=R, size=22)


def points(ink, edge):
    def op(im): clear(im, (166, 46, 236, 82)); paint(im, (164, 44, 238, 84), 'Score', ink, [(edge, 1.8)], font=R, size=25)
    return op


art('MGERK.GRT@6cfe8#0')(points((255, 235, 90), (250, 80, 20)))
art('MGERK.GRT@71830#0')(points((0, 220, 255), (0, 40, 180)))
SILVER = dict(fill=(240, 245, 245), shadow=(1, 1, (25, 45, 40)), font=R)
LILAC = dict(fill=(238, 238, 255), rings=[((45, 50, 140), 1.5)], font=R)


@art('MGERK.GRT@163cb8#0')
def _(im):
    smear(im, (14, 0, 160, 44), 84); paint(im, (14, 4, 84, 36), 'Stage', size=22, **SILVER)
    smear(im, (208, 48, 240, 92), 200); paint(im, (200, 52, 242, 84), 'pts', size=22, **SILVER)


@art('MGGRI.GRT@64790#2')
def _(im): smear(im, (14, 0, 160, 44), 84); paint(im, (14, 4, 84, 36), 'Stage', size=22, **SILVER)


@art('MGHAN.GRT@94754#0')
def _(im):
    tan = dict(fill=(255, 208, 150), rings=[((125, 80, 55), 1.6)], font=R)
    clear(im, (198, 40, 236, 82)); paint(im, (196, 42, 236, 80), 'pts', size=23, **tan)
    clear(im, (166, 82, 236, 122)); paint(im, (164, 86, 236, 120), 'shot', size=24, **tan)
    smear(im, (80, 128, 142, 175), 72); paint(im, (74, 132, 146, 164), 'shot', size=23, **LILAC)
    smear(im, (142, 176, 174, 223), 130); paint(im, (134, 180, 180, 212), 'pts', size=22, **LILAC)


@art('MGKOK.GRT@d5fd4#8')
def _(im):
    smear(im, (204, 14, 230, 60), 190); paint(im, (194, 20, 232, 52), 'pts', size=22, **SILVER)
    smear(im, (146, 70, 174, 116), 130); paint(im, (136, 76, 178, 108), 'hits', size=22, **SILVER)
    clear(im, (0, 208, 150, 250)); tan = dict(fill=(255, 235, 200), rings=[((205, 115, 25), 1.6)], font=R)
    paint(im, (1, 212, 56, 246), 'Only', size=22, **tan); paint(im, (56, 212, 89, 246), 'left', size=20, sq=.9, **tan); paint(im, (89, 212, 149, 246), 'Score', size=22, **tan)


# --- arrows and labyrinth -------------------------------------------------------------------------------------------------------------
JADE = dict(fill=[(70, 240, 220), (40, 205, 130)], rings=[((10, 35, 30), 2)], glow=(WHITE, 4, 3, .7))


@art('MGGRI.GRT@64790#8')
def _(im): flat(im, (80, 40, 214, 88)); flat(im, (250, 40, 456, 88)); paint(im, (80, 44, 210, 84), 'Retry', size=31, **JADE); paint(im, (250, 44, 458, 84), 'Back to Game', size=31, sq=.92, **JADE)


@art('MGGRI.GRT@64790#9')
def _(im): flat(im, (84, 18, 430, 66)); flat(im, (262, 60, 312, 106)); flat(im, (370, 58, 400, 66)); paint(im, (80, 20, 432, 58), 'Please select a stage', size=30, **JADE)


def board(n, others, t, ink, hi, size):
    """brush letters cut into a white board; the wood behind the Japanese comes from the other boards"""
    @art(n)
    def op(im):
        w, h = im.getchannel('A').getbbox()[2:]; q = 14, 14, w - 14, h - 14; A = np.asarray(im.crop(q)).astype(float)
        def ink_(a):
            v = a[..., :3]; m = (np.ptp(v, -1) > 42) | (v.max(-1) < 135); m[:14] = m[-14:] = m[:, :14] = m[:, -14:] = False
            return np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.MaxFilter(9))) > 0
        m = ink_(A); R_ = A.copy()
        for o in others:
            B_ = np.asarray(old(o).crop(q)).astype(float); f = m & ~ink_(B_); R_[f] = B_[f]; m &= ~f
        im.paste(Image.fromarray(R_.astype('uint8')), q[:2])
        if m.any(): fill(im, q, lambda a: m, 1)
        L = Image.new('RGBA', im.size); a = paint(L, (18, 16, w - 18, h - 16), t, ink, font=K, size=size); g = lambda d: ImageChops.offset(a, d, d)
        for c, k in (hi, g(2)), (ink, a), (tuple(v // 3 for v in ink), ImageChops.subtract(a, g(3))):
            c = Image.new('RGBA', im.size, c + (255,)); c.putalpha(k.filter(ImageFilter.GaussianBlur(.6))); im.alpha_composite(c)


W = 'MGHAN.GRT@94754#%d'
board(W % 1, [W % 5, W % 2], 'Hit!', (190, 20, 25), (255, 120, 120), 78)
board(W % 2, [W % 5, W % 1], 'Miss', (35, 60, 40), (225, 240, 225), 78)
board(W % 5, [W % 1, W % 2], 'Finish', (45, 45, 150), (165, 165, 255), 68)
board(W % 3, [W % 4], 'Big Hit!!', (190, 20, 25), (255, 120, 120), 84)
board(W % 4, [W % 3], 'Targets Ready!', (45, 45, 45), (245, 250, 250), 60)


@art(W % 6)
def _(im): clear(im, (0, 0, 512, 128)); paint(im, (14, 8, 498, 118), 'All Stages Cleared!', [(255, 0, 0), (255, 20, 0), (255, 245, 30), (255, 220, 0), (255, 50, 0), (255, 0, 0)], [(BLACK, 2.6)], glow=(WHITE, 7, 3.5, .9), font=K, size=64, sq=.9)


# --- roulette, slot machine -----------------------------------------------------------------------------------------------------------
def neon(im, r, t, top, low, edge, line):
    clear(im, r); paint(im, (r[0], r[1] - 3, r[2], r[3]), t, [top, low], [(edge, 5), (line, 4), (edge, 1.6)], size=26, sq=.92)


@art('MGRU00.GRT@14#4')
def _(im):
    neon(im, (0, 42, 212, 80), 'Betting Closed!', (225, 30, 20), (110, 0, 0), (45, 0, 0), (120, 45, 40)); neon(im, (0, 81, 212, 121), 'Select Roulette', (70, 175, 80), (10, 70, 25), (0, 35, 10), (60, 105, 65))
    neon(im, (0, 121, 212, 160), 'Select Dealer', (130, 50, 235), (50, 0, 130), (25, 0, 60), (95, 70, 140))


@art('MGRU00.GRT@14#6')
def _(im):
    for y in range(6): clear(im, (37, y * 24, 128, y * 24 + 24))
    clear(im, (4, 144, 96, 191)); clear(im, (128, 0, 256, 144)); clear(im, (97, 184, 160, 209)); clear(im, (0, 210, 256, 256))
    for y, t in enumerate(('Change View', 'Bet', 'Change Bet Mode', 'Finish Betting', 'End Game', 'Results Table')): paint(im, (38, y * 24 - 1, 127, y * 24 + 23), t, WHITE, font=R, align='l', size=15, sq=(.95, 1, .72, .82, 1, .82)[y])
    for y, t in (144, 'Skip'), (167, 'Cancel'): paint(im, (8, y, 95, y + 24), t, WHITE, font=R, align='l', size=19)
    for y, t in enumerate(('1 in 2 odds!', '1 in 4 odds!', '1 in 12 odds!', 'Three balls at once!', "Win and it's doubled!", 'Too bad! No rule!')): paint(im, (128, y * 24 - 1, 256, y * 24 + 24), t, BLACK, [(WHITE, 1.6)], font=R, size=18, sq=1 if y < 3 else .7 if y < 5 else .82)
    for x, t in (120, 'Mell'), (176, 'Cie'): fill(im, (x + 6, 162, x + 42, 178), lambda a: (a.min(-1) > 60) & (a[..., 0] > 110) | (a.max(-1) < 40), 1); paint(im, (x, 157, x + 48, 184), t, (245, 225, 130), [((25, 35, 15), 1.4)], size=17)
    paint(im, (96, 188, 160, 214), 'Rule', BLACK, [(WHITE, 1.8)], font=R, size=21)
    for y, L in (214, ('Basic', 'Single Zero', 'Europe', 'Normal')), (238, ('Cancel', 'Bet Mode', 'Flower', 'Special')):
        for i, t in enumerate(L): paint(im, (i * 72, y - 1, min(256, i * 72 + 72), y + 22), t, (15, 15, 15), font=R, size=17, sq=.74 if t == 'Single Zero' else .62 if i == 3 else .88)


@art('MGSL00.GRT@119a0#6')
def _(im): clear(im, (0, 113, 166, 136)); paint(im, (0, 111, 73, 137), 'Payouts', WHITE, font=R, size=19, sq=.95); paint(im, (74, 111, 166, 137), 'Board Game', WHITE, font=R, size=19, sq=.85)


@art('MGSL00.GRT@119a0#7')
def _(im):
    legend(im, ((38, 144, 126, 167), 'Bet'), ((38, 168, 126, 191), 'Bet x 5'), ((166, 144, 256, 167), 'End Game'), ((166, 168, 256, 191), 'Start'), size=17)
    neon(im, (0, 194, 200, 236), 'Select Slot', (45, 45, 215), (0, 0, 105), (0, 0, 60), (55, 60, 140))


# --- title pages ----------------------------------------------------------------------------------------------------------------------
PINK, RED = (255, 125, 210), (255, 70, 115)
def poem(*L):
    def op(im):
        clear(im, (0, 0, 256, 256))
        for i, (t, c) in enumerate(L): paint(im, (2, i * 46 - 4, 256, i * 46 + 42), t, c, [((255, 185, 230), .8)], font=K, align='l', size=38)
    return op


art('MGTT00.GRT@18#9')(poem(('~Thou', PINK), ('shalt not', PINK), ('die~', PINK)))
art('MGTT00.GRT@18#10')(poem(('~Thou', PINK), ('shalt not', PINK), ('fold~', RED)))


TT = 'MGTT02.GRT@14#%d'
class Scene:
    """a 640x480 page out of five pictures"""
    def __init__(self, first):
        self.n = [TT % (first + i) for i in range(5)]; self.p = [((0, 16, 256, 256), (0, 0)), ((0, 16, 256, 256), (256, 0)), ((0, 0, 256, 240), (0, 240)), ((0, 0, 256, 240), (256, 240))]
        self.p = list(zip(self.n, *zip(*self.p))) + [(self.n[4], (0, 16, 128, 256), (512, 0)), (self.n[4], (128, 0, 256, 240), (512, 240))]
        self.im = Image.new('RGBA', (640, 480))
        for n, r, at in self.p: self.im.paste(old(n).crop(r), at)

    def cut(self, *I):
        for n, r, at in self.p: I[self.n.index(n)].paste(self.im.crop(at + (at[0] + r[2] - r[0], at[1] + r[3] - r[1])), r[:2])


def silk(a, b, c, k=1.):
    """wavy streaks between three colours"""
    def f(m):
        y, x = np.mgrid[:m.height, :m.width] / k; v = np.sin(x * .045 + y * .075 + 1.6 * np.sin(y * .05 - x * .021) + .8 * np.sin(x * .11 + y * .02)) * .5 + .5; v = v ** 2
        q = [np.interp(v, (0, .6, 1), (a[i], b[i], c[i])) for i in range(3)]; return Image.fromarray(np.dstack(q).astype('uint8'))
    return f


def steel(m):
    y = np.arange(m.height); v = (np.sin(y * .9) + np.sin(y * .37 + 1) + np.sin(y * 1.9)) / 6 + .5; g = np.stack([np.interp(v, (0, .55, 1), t) for t in ((45, 125, 225), (80, 160, 240), (92, 168, 240))], -1)
    return Image.fromarray(g[:, None].repeat(m.width, 1).astype('uint8'))


def logo(im, L, fill, font=S, z=1., soft=True):
    """big letters: L = (letters, x, base line, size); outline black, white, black with a thick right lower edge"""
    Q = 4
    def mask(w=0, d=0):
        m = Image.new('L', (im.width * Q, im.height * Q)); D = ImageDraw.Draw(m)
        for t, x, y, s in L:
            f = G.ImageFont.truetype(font, s * Q)
            for e in range(d * 2 + 1): D.text((x * Q + e * Q // 2, y * Q + e * Q // 2), t, 255, font=f, anchor='ls', stroke_width=round(w * Q))
        return m.resize(im.size, Image.LANCZOS)
    def lay(c, a): c = c.convert('RGBA') if isinstance(c, Image.Image) else Image.new('RGBA', im.size, c + (255,)); c.putalpha(a); im.alpha_composite(c)
    if soft: lay((40, 25, 50), ImageChops.offset(mask(4), 5, 5).filter(ImageFilter.GaussianBlur(3)).point(lambda v: v * 6 // 10))
    lay((60, 55, 65), mask(4.4, 2)); lay(WHITE, mask(3.6, 2)); lay(BLACK, mask(1.6, 2)); m = mask(); lay(fill(m), m)


def spread(m, n): return np.asarray(Image.fromarray(m.astype('uint8') * 255).filter(ImageFilter.MaxFilter(n))) > 0
def petal(im, x, y):
    c = Image.new('RGBA', (124, 128)); D = ImageDraw.Draw(c); q = [(8, 118), (14, 62), (30, 32), (52, 14), (76, 8), (84, 34), (112, 20), (110, 58), (94, 88), (60, 106)]
    D.polygon(q, (255, 130, 190, 255)); D.line(q + q[:2], (45, 20, 40, 255), 7, 'curve'); im.alpha_composite(c.resize((31, 32), Image.LANCZOS), (x, y))


def area(size, *P):
    a = Image.new('L', size); D = ImageDraw.Draw(a)
    for q in P: D.polygon(q, 255)
    return np.asarray(a) > 0


CASINO, WARS = silk((225, 10, 75), (240, 25, 90), (255, 140, 180)), silk((70, 45, 165), (125, 85, 205), (175, 135, 235))


def line(x, y, *L):
    """(letters, size, space before) one after the other"""
    out = []
    for t, z, d in L: out.append((t, x + d, y, z)); x += d + G.ImageFont.truetype(S, z * 4).getlength(t) / 4
    return out


def commas():
    """the three dark commas of the emblem (0..1 per pixel); measured on the visible parts"""
    y, x = np.mgrid[:1920, :2560] / 4; u, v = (x - 250.2) / 97.7, (y - 224.1) / 88; o = np.zeros(x.shape, bool)
    for k in range(3):
        t = np.radians(31.3 + 120 * k); o |= np.hypot(u - .549 * np.cos(t), v - .549 * np.sin(t)) < .423
        th = (np.degrees(np.arctan2(v, u)) - 120 * k + 180) % 360 - 180; o |= (th > -75.7) & (th < 30) & (np.hypot(u, v) > np.interp(th, np.linspace(-75.7, 15, 5), (.99, .855, .709, .622, .559)))
    return o.reshape(480, 4, 640, 4).mean((1, 3))


@art(*[TT % i for i in range(5)])
def _(*I):
    s = Scene(0); im = s.im; a = np.asarray(im)[..., :3].astype(int).copy(); size = im.size; y, x = np.mgrid[:480, :640]
    Q = ([200, 412, 272, 412, 276, 452, 428, 442, 434, 505, 290, 560, 434, 655, 440, 692, 400, 730, 335, 715, 240, 645, 90, 840, 45, 848, 28, 800, 110, 715, 165, 632, 42, 642, 42, 582, 190, 535],
         [28, 842, 90, 808, 250, 782, 280, 752, 330, 740, 380, 730, 440, 722, 448, 790, 428, 880, 434, 900, 440, 1010, 400, 1098, 340, 1090, 240, 1155, 190, 1195, 120, 1195, 28, 1155, 28, 1085, 48, 900])
    blue = (a[..., 2] > 150) & (a[..., 0] < 130) & (a[..., 1] < 130) & (x > 227) & (y < 300)
    m = spread((a[..., 0] > 190) & (a[..., 1] < 135) & (a[..., 2] > 165) & (x > 280), 13) | spread((a[..., 0] > 190) & (a[..., 1] < 135) & (a[..., 2] > 165) & (x > 370), 23) | spread(area(size, *[[(q[i] / 3 + 90, q[i + 1] / 3 + 20) for i in range(0, len(q), 2)] for q in Q]), 7) & ~spread(blue, 3)
    m |= (x >= 215) & (x < 350) & (y >= 316) & (y < 336) | (x > 278) & (x < 350) & (y > 107) & (y < 133)
    plate = (x >= 122) & (x < 378) & (y >= 93) & (y < 353); ring = np.hypot((x - 250) / 98, (y - 223) / 91); beige = np.median(a[140:150, 140:160], (0, 1)); out = a.copy()
    todo = m & plate; out[todo] = beige; free = ~m & ~spread((a[..., 2] > a[..., 0] + 25) & plate, 7)
    q = todo & (ring > .935) & (ring < 1.02); near_ = np.arange(.935, 1.025, .005); C_ = np.array([np.median(a[free & (abs(ring - t) <= .0025) & (y > 224) & (x > 240)], 0) for t in near_])
    out[q] = np.stack([np.interp(ring[q], near_, C_[:, k]) for k in range(3)], -1)                 # ring: the usual colour at this distance
    part = todo & (ring <= .935); red = commas()[..., None]; out[part] = (red * (107, 0, 0) + (1 - red) * beige)[part]
    # frame: mirrored, or from another place of the same side
    for q, L in ((plate & (x >= 378 - 20), [(499 - x, y)] + [(x, y + d) for d in (60, -60, 120, -120, 180)]), (plate & (x < 142), [(499 - x, y + d) for d in (0, 60, -60, 120, -120)]),
                 (plate & (y < 109) & (x >= 142) & (x < 358), [(499 - x, y)]), (plate & (y >= 337) & (x >= 142) & (x < 358), [(x + 30, y), (x + 40, y), (499 - x, y)])):
        q = q & todo
        for X, Y in L: X, Y = X.clip(0, 639), Y.clip(0, 479); ok = q & ~m[Y, X] & plate[Y, X] & ((Y > 112) & (Y < 334) | (Y == y)); out[ok] = a[Y, X][ok]; q = q & ~ok
    new = Image.fromarray(out.astype('uint8')).convert('RGBA'); frame = new.crop((122, 93, 378, 353)); G.inpaint(new, (0, 0, 640, 480), lambda c: m & ~plate | (x >= 118) & (x < 382) & (y >= 89) & (y < 357), 0); new.paste(frame, (122, 93)); im.paste(new)
    for t, X in ('G', 250), ('E', 277), ('K', 304), ('I', 331): paint(im, (X - 10, 317, X + 10, 336), t, WHITE, shadow=(1, 1, (150, 70, 60)), font=S, size=14)
    logo(im, line(262, 142, ('C', 112, 0), ('asino', 88, -4)), silk((240, 60, 190), (255, 75, 235), (255, 150, 240))); logo(im, line(66, 372, ('W', 118, 0), ('ars', 88, -17)), steel); petal(im, 292, 262); s.cut(*I)


def bad(a): return (a.max(-1) < 135) | (np.ptp(a, -1) > 105) | (a[..., 2] > a[..., 0] + 20)


def erase(im, letters, keep, under, colour):
    """Japanese letters (true in letters, inside of the picture) away; what lies in the polygon under gets one colour, the rest comes from around it"""
    m = spread(letters & ~keep, 11) & ~keep; u = m & area(im.size, under); im.paste(colour + (255,), mask=Image.fromarray(u.astype('uint8') * 255)); m &= ~u; G.inpaint(im, (0, 0, *im.size), lambda a: m, 0)


def second(*I):
    s = Scene(5); im = s.im; a = np.asarray(im)[..., :3].astype(int); y, x = np.mgrid[:480, :640]
    letters = ((a.min(-1) < 150) | (np.ptp(a, -1) > 95)) & ((x < 396) | (y < 204) | (a[..., 1] < 100)) & (x > 44) & (x < 424) & (y > 148) & (y < 302)
    keep = area(im.size, [(384, 262), (640, 262), (640, 0), (424, 0), (424, 262)], [(384, 262), (440, 262), (440, 310), (384, 310)], [(394, 100), (430, 100), (430, 176), (394, 176)])
    erase(im, letters, keep, [(396, 170), (426, 170), (426, 264), (404, 264), (401, 200)], (255, 145, 205))
    L = line(52, 262, ('C', 108, 0), ('asino', 66, -2), ('W', 98, 8), ('ars', 66, -14)); logo(im, L[:2], CASINO); logo(im, L[2:], WARS); petal(im, 396, 175); s.cut(*I)


if original(M + TT % 7) is not None: art(*[TT % i for i in range(5, 10)])(second)              # number 7 has layout 18: sw3_pic must know it


@art(*[TT % i for i in range(10, 15)])
def _(*I):
    s = Scene(10); im = s.im; a = np.asarray(im)[..., :3].astype(int); y, x = np.mgrid[:480, :640]
    keep = area(im.size, [(288, 256), (640, 256), (640, 300), (288, 300)], [(108, 279), (640, 279), (640, 300), (108, 300)], [(398, 0), (640, 0), (640, 300), (418, 300), (418, 232), (426, 225), (426, 171), (412, 171), (398, 158)])
    erase(im, bad(a) & (x > 54) & (x < 426) & (y > 146) & (y < 292) & ((x < 372) | (y > 162)), keep, [(404, 158), (411, 180), (413, 205), (409, 232), (400, 262), (440, 262), (440, 158)], (253, 249, 246))
    L = line(58, 262, ('C', 104, 0), ('asino', 64, -2), ('W', 94, 8), ('ars', 64, -14)); logo(im, L[:2], CASINO); logo(im, L[2:], WARS); petal(im, 393, 169)
    smear(im, (138, 290, 506, 316), 137); f = G.ImageFont.truetype(S, 28); L = ('~Is My ', WHITE), ('Wallet', (255, 250, 150)), (' Burning?~', WHITE); X = 321 - sum(f.getlength(t) for t, _ in L) / 2
    for t, c in L: paint(im, (round(X), 287, round(X) + 300, 317), t, c, shadow=(1, 1, (70, 130, 100)), font=S, size=28, align='l'); X += f.getlength(t)
    s.cut(*I)


def small(first, w=176, h=132):
    """the little picture of a page: only what differs from the Japanese page is replaced"""
    def op(im):
        s = Scene(first); a = s.im.copy(); I = [Image.fromarray(english(M + n)) for n in s.n]
        b = Image.new('RGBA', a.size)
        for n, r, at in s.p: b.paste(I[s.n.index(n)].crop(r), at)
        m = ImageChops.difference(a.convert('RGB'), b.convert('RGB')).convert('L').point(lambda v: 255 * (v > 6)).filter(ImageFilter.MaxFilter(7))
        b, m = (ImageChops.offset(i, 0, 16).resize((w, h), Image.LANCZOS) for i in (b, m)); im.paste(b, mask=m)               # the small ones begin 16 lines higher
    return op


for n, f in ('7b29808', 0), ('7b2f808', 5), ('7b36008', 10):
    if M + TT % (f + 2) in T: T['s3d1:ADVDATA/CG_ALL1.DAT@%s#0' % n] = small(f)
