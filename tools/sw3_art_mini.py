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


def flat(im, rect): im.paste(G.mode(im, rect), rect)


# --- Blackjack, poker -----------------------------------------------------------------------------------------------------------
EDGE = [((25, 8, 12), 1.6)]


@art('MGBJ01.GRT@14#5')
def _(im):
    smear(im, (4, 92, 83, 114), 5); paint(im, (5, 91, 82, 115), 'Insurance', WHITE, [((20, 50, 50), 1.4)], font=C)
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
    e = 4 if h > 30 else 1
    for i, t in enumerate(texts):
        r = x + e, y + e + i * step, x + w - e, y + h - e + i * step; c = G.mode(im, r); im.paste(c, (r[0], r[1] + 5, r[2], r[3] - 5)); im.paste(c, (r[0] + 5, r[1], r[2] - 5, r[3]))
        paint(im, (x + 2, r[1] - 3, x + w - 2, r[3] + 3), t, WHITE, EDGE, size=19, sq=1 if len(t) < 7 else .8)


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
    felt = Image.fromarray((felt + tone - felt.mean((0, 1))).clip(0, 255).astype('uint8')).convert('RGBA')
    big = Image.new('RGBA', (176, 38)); big.paste(im.crop((144, 0, 256, 38))); big.paste(im.crop((144, 96, 176, 134)), (112, 0))
    def pill(p, x, y, t):
        for a in (6, 30): p.paste(felt.crop((0, 4, 106, 22)), (x + a, y + 10))
        p.paste(felt, (x + 18, y + 6)); paint(p, (x + 5, y + 3, x + 139, y + 35), t, WHITE, [((10, 70, 20), 1.2)], font=R, size=22, sq=.85 if len(t) > 11 else 1)
    for y, t in (0, 'Poker'), (48, 'Blackjack'), (96, 'Slot Machine'), (144, 'Roulette'), (192, 'Entrance'): pill(im, 0, y, t)
    side = Image.new('RGBA', (176, 38)); side.paste(im.crop((144, 48, 256, 86))); side.paste(im.crop((144, 144, 176, 182)), (112, 0))
    for y, p, t in (0, big, 'Prize Exchange'), (48, side, 'Salon'):
        if y: im.paste(felt.crop((0, 0, 94, 26)), (162, 54)); paint(im, (154, 51, 278, 83), t, WHITE, [((10, 70, 20), 1.2)], font=R, size=22); continue
        pill(p, 0, 0, t); im.paste(p.crop((0, 0, 112, 38)), (144, 0)); im.paste(p.crop((112, 0, 144, 38)), (144, 96))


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
        fill(c, (x, 1, 278, 54), hit, 3); paint(c, (mid - 124, 4, mid + 124, 52), t, fill_, ring, **k)
        if rules: fill(c, (98, 98, 222, 138), near(BLUE, d=170), 3); paint(c, (98, 97, 214, 138), 'Rules', BLUE, [(WHITE, 2.5)], size=30)
    return op


near = G.near
RING = [(WHITE, 3)]
BJ = dict(t='Blackjack', fill_=(110, 48, 20), ring=RING, hit=near((110, 48, 20), (15, 40, 150), (10, 50, 120), d=150))
for a, b in ('MGCS_00.GRT@1c#14', 'MGCS_00.GRT@1c#17'), ('MGMENUBJ.GRT@18#9', 'MGMENUBJ.GRT@18#4'): art(a, b)(title(**BJ, rules=True))
art('MGMENUPOK.GRT@18#9', 'MGMENUPOK.GRT@18#4')(title('Poker', (58, 0, 170), RING, near((58, 0, 170), (100, 0, 0), d=130), rules=True))
