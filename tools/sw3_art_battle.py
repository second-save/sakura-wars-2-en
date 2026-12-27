"""Battle interface, Koubu Knuckle minigame, white sentences before the last battle"""
import numpy as np
from PIL import ImageFilter
from sw3_gfx import *

WHITE, BLACK, GLASS = (255, 255, 255), (0, 0, 0), (0, 0, 0, 136)


def letter(im, rect, t, bands, size, strokes=(), align='c', blur=0, **k):
    """word squeezed sideways where it is too wide. bands = colours from the top to the foot of the letters; strokes = [(colour, width)..], widest first"""
    x0, y0, x1, y1 = rect; w, h = x1 - x0, y1 - y0; k = dict(font=C, hard=False, size=size) | k; sw = max([s for _, s in strokes], default=0)
    W = int(G.lines(t, k['font'], size, sw, 1)[2]) + 3
    if align == 'l' and W < w: w = W
    W = max(w, W); a = np.linspace(-.37, .37, len(bands)) * size + h / 2; ink = np.stack([np.interp(np.arange(h) + .5, a, c) for c in zip(*bands)], -1)
    for c, s in (*strokes, (None, 0)):
        L = Image.new('RGBA', (W, h), WHITE + (0,)); G.text(L, (0, 0, W, h), t, WHITE, WHITE if s else None, s, **k); m = L.getchannel('A')
        if blur and c: m = m.filter(ImageFilter.GaussianBlur(blur))
        o = np.zeros((h, w, 4), 'u1'); o[..., :3] = c or np.round(ink)[:, None]; o[..., 3] = np.asarray(m.resize((w, h), Image.LANCZOS))
        im.alpha_composite(Image.fromarray(o), (x0, y0))


# --- battle interface ---------------------------------------------------------------------------------------------------------
def button(x, y, w, t, red, size=17):
    def op(im):
        g = np.sin(np.linspace(0, np.pi, w))[None, :, None]; lo, hi = (np.array(c) for c in (((192, 34, 72), (204, 72, 104)) if red else ((34,) * 3, (68,) * 3)))
        b = np.empty((24, w, 4), 'u1'); b[..., 3] = 255; b[..., :3] = lo + (hi - lo) * g; b[[0, -1], :, :3] = b[:, [0, -1], :3] = (187, 0, 34) if red else BLACK
        c = Image.fromarray(b); letter(c, (3, 0, w - 3, 24), t, [WHITE if red else (187,) * 3], size, [((125, 45, 65) if red else (24,) * 3, 2.5)], blur=1.5); im.paste(c, (x, y))
    return op


def glass(rect, t, size, align='l'):
    """white word with a shadow on the half transparent black"""
    def op(im):
        im.paste(GLASS, rect); x0, y0, x1, y1 = rect; x0 += align == 'l'
        letter(im, (x0 + 2, y0 + 2, x1, y1), t, [BLACK], size, align=align); letter(im, (x0, y0, x1 - 2, y1 - 2), t, [(238,) * 3], size, align=align)
    return op


LEFT, RIGHT = ['Pilot', 'Machine', 'Durability', 'Spirit'], ['Pilot', 'Armor', 'Trust', 'Total', 'Attack', 'Defense', 'Move']
def labels(special):
    return both(*[button(i * 56, y * 24, 56, t, i) for y, t in enumerate(['Undo', 'End', 'Info', 'Call', 'Cover', 'Captain']) for i in (0, 1)], button(112, 0, 56, 'System', 0), button(168, 0, 56, 'System', 1),
                *[glass((112, 24 + i * 24, 184, 48 + i * 24), t, 17) for i, t in enumerate(LEFT + [special])], *[glass((208, 72 + i * 24, 256, 96 + i * 24), t, 15, 'c') for i, t in enumerate(RIGHT)])


def plate(x, y, w, t, c):
    """upright plate: one word on one or two lines; w = width of the face, narrow while the plate turns"""
    def op(im):
        im.paste(G.mode(im, (x, y, x + w, y + 34)), (x, y, x + w, y + 34)); L = Image.new('RGBA', (20, 36), (c,) * 3 + (0,)); n = t.split('\n')
        for i, l in enumerate(n): letter(L, (1, i * 15 + 3 if len(n) > 1 else 0, 20, i * 15 + 18 if len(n) > 1 else 36), l, [(c,) * 3], 15)
        s = L.resize((w, 36), Image.LANCZOS)
        if w > 16: im.alpha_composite(Image.composite(Image.new('RGBA', s.size, (0, 0, 0, 255)), Image.new('RGBA', s.size), s.getchannel('A')), (x + 1, y))
        im.alpha_composite(s, (x, y - 1))
    return op


ON, OFF, UI = 'Acti\nvate', 'Can\ncel', 's3d1:SLG/G01/SMAP01.ESM@1a0f28#%d'
T[UI % 0] = labels('Special:')
T['s3d1:SLG/G18/SMAP18.ESM@19bcb4#0'] = labels('Special')
T[UI % 2] = T['s3d1:SLG/G18/SMAP18.ESM@19bcb4#2'] = both(*[plate(2 + i * 32, 3, 19, t, c) for i, (t, c) in enumerate([('Char\nge', 204), ('Char\nge', 102), ('De\nfend', 204), ('De\nfend', 102), ('Heal', 204), ('Heal', 102), (ON, 204), (OFF, 204)])],
                                                            plate(100, 51, 16, ON, 153), plate(136, 51, 8, ON, 130), plate(199, 51, 8, OFF, 120), plate(228, 51, 16, OFF, 153))


def shield(x, y, c):
    """DEF on a lamp; the lamp's slanting shade is computed from the pixels between the strokes"""
    def op(im):
        r = x + 2, y + 2, x + 26, y + 22; a = np.array(im.crop(r).convert('RGB')).astype(float); Y, X = np.mgrid[:20, :24]; M = np.stack([X, Y, X * Y, X * X, Y * Y, X * 0 + 1], -1).reshape(-1, 6); p = a.reshape(-1, 3)
        ok = p[:, 1] <= np.median(p[:, 1])
        for _ in range(4): s = np.linalg.lstsq(M[ok], p[ok], rcond=None)[0]; ok = np.abs(p - M @ s).sum(-1) < 40
        im.paste(Image.fromarray((M @ s).clip(0, 255).round().astype('u1').reshape(20, 24, 3)), r[:2]); letter(im, (x + 2, y + 2, x + 26, y + 22), 'DEF', [c], 16, font=B)
    return op


T[UI % 3] = both(shield(92, 4, (85, 51, 68)), shield(216, 4, (85, 51, 68)), shield(92, 128, WHITE), button(200, 200, 56, 'Aerial', 0))


def lamps(im):
    for y, c in (120, (238, 140, 170)), (144, WHITE): im.paste(im.crop((220, y + 48, 248, y + 72)), (220, y)); letter(im, (222, y + 2, 246, y + 22), 'DEF', [c], 16, font=B)
    shield(180, 192, (85, 51, 68))(im)


T[UI % 5] = lamps


def ranges(im):
    L = Image.new('RGBA', (408, 24), GLASS)
    for x, t in (14, 'A: Move Range'), (138, 'X: Attack Range'), (272, 'Y: Special Range'): letter(L, (x, 0, x + 132, 24), t, [(238,) * 3], 18, align='l')
    im.paste(L.crop((0, 0, 192, 24)), (8, 80)); im.paste(L.crop((192, 0, 408, 24)), (8, 112))


T[UI % 4] = both(*[both(lambda im, y=y: im.paste((0, 0, 0, 204), (40, y, 151, y + 2)), glass((40, y + 2, 151, y + 24), t, 19, 'c')) for y, t in ((40, 'Ranged Attack'), (164, 'Melee Attack'))], ranges)
T[UI % 7] = both(*[button(0, i * 24, 112, t, i > 1, 18) for i, t in enumerate(['Options', 'Suspend'] * 2)])

# --- Koubu Knuckle ------------------------------------------------------------------------------------------------------------
KK = 's3d1:SLG/GKK/MG_KK.BP1@0#%d'
def title(im):
    L = Image.new('RGBA', (512, 256))
    for i, n in enumerate((1, 4)): L.paste(Image.fromarray(original(KK % n)), (i * 256, 0))
    fill(L, (250, 45, 288, 76), G.near((74, 58, 106), d=90), 2); fill(L, (250, 74, 286, 92), lambda a: G.near((10, 50, 60), d=75)(a) | (a.min(-1) > 235), 2)
    a = np.array(L); Y, X = np.mgrid[43:94, 0:512]; sky = np.median(a[43:94, 92:99, :3].astype(float), 1)[:, None]      # left of the sword the sunset is free of letters
    m = (np.clip(X - 127 + np.clip(Y - 58, 0, 3) - np.maximum(0, Y - 70) * .63, 0, 1) * np.clip((262 - X) / 10, 0, 1))[..., None]; a[43:94, :, :3] = a[43:94, :, :3] * (1 - m) + sky * m; L = Image.fromarray(a); r = 129, 43, 292, 93
    letter(L, r, 'Koubu Knuckle', [WHITE], 34, [((255, 252, 225), 5)], font=K, blur=3)
    letter(L, r, 'Koubu Knuckle', [(255, 40, 16), (250, 170, 50), (252, 240, 110), (255, 255, 240)], 34, [((74, 58, 106), 2)], font=K); return L


T[KK % 1] = lambda im: title(im).crop((0, 0, 256, 256))
T[KK % 4] = lambda im: title(im).crop((256, 0, 512, 256))


def caption(rect, t, bands, size, strokes, **k):
    def op(im): clear(im, rect); letter(im, rect, t, bands, size, strokes, **k)
    return op


AQUA = [(118, 255, 255), (118, 255, 255), (222, 255, 180), (222, 255, 180), (118, 255, 255), (118, 255, 255)]
T[KK % 5] = both(*[caption((x, 120, x + 126, 152), t, AQUA, 25, [((88, 68, 52), 2)], font=B) for x, t in ((2, 'Ranking'), (130, 'Clear Record'))])
GREY = [(153,) * 3, (153,) * 3, (119,) * 3]
T['s3d1:SLG/GKK/MG_KK1.BP1@0#0'] = both(*[caption(r, t, GREY, 28, [((34,) * 3, 2.5)], font=S) for r, t in (((1, 177, 163, 215), 'Quit Game'), ((167, 177, 238, 215), 'Resume'), ((1, 217, 125, 255), 'Retry'))])
ICE = [(136, 102, 255), (136, 102, 255), (102, 238, 255), (102, 238, 255), (136, 102, 255), (136, 102, 255)]
PANEL = 's3d1:SLG/GKK/PANEL.BP1@0#%d'
T[PANEL % 10] = both(*[caption(r, t, ICE, 40, [(WHITE, 4), (BLACK, 2)], font=S) for r, t in (((0, 156, 95, 210), 'Koubu'), ((96, 156, 236, 210), 'Ogami'))])


def signs(texts, *bands):
    def op(im):
        for i, t in enumerate(texts): r = 16, i * 64 + 17, 246, i * 64 + 50; G.blank(im, r); letter(im, (20, r[1], 242, r[3]), t, bands[i % len(bands)], 28, [(bands[i % len(bands)][1], .5)], font=S)
    return op


GOLD, GREEN, BLUE = [(255, 205, 100), (255, 255, 130), (240, 255, 135), (255, 205, 100)], [(60, 255, 100), (0, 238, 34), (60, 255, 100)], [(136, 153, 238), (110, 240, 255), (110, 240, 255), (120, 160, 238)]
T[PANEL % 4] = signs(['Champs-Élysées', 'Place de la Concorde', 'The Louvre', 'The Opera House'], GOLD)
T[PANEL % 5] = signs(['Outside Notre-Dame', 'Inside Notre-Dame', 'Destroy the Cars!', 'Recover the Treasure!'], GOLD, GOLD, GREEN, GREEN)
T[PANEL % 8] = signs(['Prélude', 'Berceuse', 'Nocturne', 'Sérénade'], BLUE)
T[PANEL % 9] = signs(['Marche', 'Symphonie'], BLUE)


# --- sentences: the 512 pixels are stretched to the 640 of the screen, so the letters are drawn narrow ----------------------------
def sentence(t):
    def op(im): L = Image.new('RGBA', (640, 512), BLACK + (255,)); word(L, (0, 256 - 60, 640, 256 + 60), t, (238,) * 3, size=25, lead=1.3); return L.resize(im.size, Image.LANCZOS)
    return op


for n, t in {'21c8': 'Never again...', '44318': 'Never again...', '12a10': "Like I'll never see you again, Ogami...", '33ab8': 'As though I shall never see you again...', '54b60': "I feel like I won't ever get to see you again,\nIchiro...",
             '75c08': "Like I'm never gonna see you again...", '96cb0': 'I feel as if I will never see you again, Ogami...'}.items(): T['s3d3:SLG/G16/E/CH11011C02.BT1@%s#0' % n] = sentence(t)
