"""Oogami, minigame pictures: rules, controls, menus and record pages (XXGAM*), the games themselves (GAME*), the tickets (GM2TCK).
pictures(read) -> {file name: new bytes}; CLI: check sheets work/ogs/mini-*.png (Japanese left, English right) + self-check"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import og_adc, og_art_system
from sw3_gfx import B, C, K, R, S, fill
from sw3_art_mini import paint

BLACK, WHITE = (0, 0, 0), (255, 255, 255)
START, PRACTICE, QUIT, RETRY, RESUME, ERASE = 'Start', 'Practice', 'Quit', 'Retry', 'Resume', 'Erase Record'
UNUSED, TO_MENU, PICK = 'Not used', 'Back to Menu', 'Choose your opponent'


# --- helpers -------------------------------------------------------------------------------------------------------------------
def squeeze(im, w, h=None): return im.convert('RGBa').resize((w, h or im.height), Image.LANCZOS).convert('RGBA')


def let(t, size, ink, rings=(), w=None, font=B, shadow=None, slant=0):
    """lettering on nothing, cut to its size; narrower than w; slant = dots to the right per dot up"""
    im = Image.new('RGBA', (size * (len(t) + 3), size * 3)); paint(im, (0, 0, *im.size), t, ink, rings, shadow, size=size, font=font)
    if slant: im = im.convert('RGBa').transform(im.size, Image.AFFINE, (1, slant, -slant * im.height / 2, 0, 1, 0), Image.BICUBIC).convert('RGBA')
    im = im.crop(im.getbbox()); return squeeze(im, w) if w and im.width > w else im


def left(im, x, y, t, size, ink, font=R, w=None):
    """one line of text, its left end at x, the feet of its letters at y"""
    q = 4; f = ImageFont.truetype(font, size * q); n = f.getlength(t) / q; k = min(1, w / n) if w else 1
    m = Image.new('L', (int(n * q) + 8 * q, size * 2 * q)); ImageDraw.Draw(m).text((q, size * 1.4 * q), t, 255, font=f, anchor='ls'); m = m.resize((max(1, round(m.width / q * k)), size * 2), Image.LANCZOS)
    L = Image.new('RGBA', im.size, ink + (0,)); a = Image.new('L', im.size); a.paste(m, (round(x - k), round(y - size * 1.4))); L.putalpha(a); im.alpha_composite(L); return n * k


def tones(im, n=6):
    """colours of coloured lettering from top to bottom (without its black and white outlines)"""
    a = np.asarray(im).astype(int); on = (a[..., 3] > 200) & (a[..., :3].max(2) - a[..., :3].min(2) > 60) & (a[..., :3].max(2) > 90); y = np.flatnonzero(on.any(1)); e = np.linspace(y[0], y[-1] + 1, n + 1).astype(int)
    return [tuple(int(v) for v in np.median(a[p:q][on[p:q]][:, :3], 0)) for p, q in zip(e, e[1:]) if on[p:q].any()]


def hard(im, c):
    """flat colour without soft edges (textures of few colours)"""
    a = np.asarray(im)[..., 3:] > 127; return Image.fromarray((a * (*c, 255)).astype(np.uint8))


PAIRS = {}         # for the check: which frames were redrawn


def pair(read, f): P = PAIRS[f % 'A'] = og_adc.Pair(read(f % 'A'), read(f % 'B')); P.seen = set(); return P


def middle(im, p, x=0, y=0): im.alpha_composite(p, (round(im.width / 2 + x - p.width / 2), round(im.height / 2 + y - p.height / 2)))


def redraw(P, g, n, f, quads=None):
    """f(picture of the frame, or of these quads) paints into it; the picture goes back to where it came from in the textures. blank: f gets an empty picture"""
    P.seen.add((g, n)); a = P.G[g]; F = [a.frames[n][i] for i in quads] if quads else a.frames[n]; Q = [a.quads[q] for q in F]; x0, y0 = min(-q[2] for q in Q), min(-q[3] for q in Q)
    O = [t for _, t in P.T][P.first[g]:]; keep, a.frames[n] = a.frames[n], F; im = og_adc.draw(a, n, O); a.frames[n] = keep; im = f(im) or im; new = np.asarray(im); done = np.zeros(new.shape[:2], bool)
    for w, h, cx, cy, u, v, u2, v2, t, _ in Q:
        T = P.S[P.first[g] + t]; u, v, u2, v2 = u & 255, v & 255, (u2 - 1 & 255) + 1, (v2 - 1 & 255) + 1; X, Y = u * T.shape[1] // 256, v * T.shape[0] // 256; x, y = -cx - x0, -cy - y0
        w, h = min(w, u2 * T.shape[1] // 256 - X), min(h, v2 * T.shape[0] // 256 - Y)
        p = new[y:y + h, x:x + w].copy(); d = done[y:y + h, x:x + w]; p[d] = 0; d[:] = True; T[Y:Y + h, X:X + w] = p[:T.shape[0] - Y, :T.shape[1] - X]


def room(P, g, n, x, y, X, Y):
    """gives a replaced frame a larger share of the texture (dots of the texture): places that no frame shows; done() leaves out what others use"""
    q = P.G[g].quads[P.G[g].frames[n][0]]; T = P.S[P.first[g] + q[8]]; h, w = T.shape[:2]; q[4:8] = x * 256 // w, y * 256 // h, X * 256 // w, Y * 256 // h


def fresh(*things):
    """for redraw: only these (picture, x, y from the middle)"""
    def f(im): im = Image.new('RGBA', im.size); [middle(im, *t) for t in things]; return im
    return f


def rows(P, g, n, pics):
    """frame of separate rows: quad i -> (picture, x, y)"""
    N = range(len(P.G[g].frames[n])); assert len(pics) == len(N), (g, n)
    for (*_, i), (p, x, y) in zip(places(P, g, n), pics): P.text(g, n, p, x, y, keep=set(N) - {i})


def places(P, g, n): return sorted(((-q[2], -q[3], q[0], q[1], i) for i, q in enumerate(P.G[g].quads[i] for i in P.G[g].frames[n])), key=lambda r: r[1])


# --- rules, controls and record pages -------------------------------------------------------------------------------------------
MOVE = 'Move (up/down)'
PAGES = {
    'XXGAM0': ('The Blazing Flyer Handout', ['Hand out show flyers', 'to the people of the', 'capital with good', 'timing!'], 'flyers', [MOVE, 'Hand out below', 'Hand out above', UNUSED, 'Hand out above']),
    'XXGAM1': ('Thank You Again Tonight, Ticket Taker', ['Send guests to the', 'right floor and take', 'their show tickets.', 'Watch out for fakes!'], 'guests', ['Send to 2nd floor', 'Send to 1st floor', 'Turn away', 'Turn away']),
    'XXGAM2': ('Showdown in the Bath', ['Hit the soap with', 'your deck brush and', 'shoot it into your', 'opponent’s goal!'], 'pts', [MOVE, 'Shoot', 'Dash', 'Dash', UNUSED]),
    'XXGAM3': ('Koubu Inspection: All Clear', ['Move the panels to', 'guide the Koubu into', 'the hangar within', 'the time limit.'], 'Koubu', ['Move cursor', 'Select panel', 'Koubu dash', UNUSED, UNUSED]),
    'XXGAM5': ('Clear and Overhead Danger', ['Pilot the Koubu and', 'shoot the demons.', 'Watch out for your', 'own shots, too!'], 'pts', ['Move the Koubu', 'Shoot', UNUSED, UNUSED, UNUSED]),
    'XXGAM6': ('Showdown in the Bath', ['Hit the soap with', 'your deck brush and', 'shoot it into your', 'opponent’s goal!', 'First to 3 pts wins!'], 'pts', [MOVE, 'Shoot', 'Dash', 'Dash', UNUSED])}


def menu(P, g, n, texts, at):
    """a line of words, each with its middle at x"""
    b = P.box(g, n); im = Image.new('RGBA', (560, 48))
    for t, x in zip(texts, at): p = let(t, 24, BLACK, w=114, font=C if t == ERASE else R); base = let('H', 24, BLACK, font=R).height; im.alpha_composite(p, (280 + x - p.width // 2, 36 - base - (1 if t == 'Quit' else 0)))
    P.text(g, n, im, -280, (b[1] + b[3]) // 2 - 27)


def page(read, stem):
    P = pair(read, stem + '_%s.BIN'); title, rule, unit, keys = PAGES[stem]; X = -165, 0, 165
    p = let(title, 34, BLACK, font=K, w=372); b = P.box(0, 27); P.text(0, 27, p, -p.width // 2, (b[1] + b[3]) // 2 - p.height // 2, wide=500); room(P, 0, 27, 80, 448, 512, 512)
    im = Image.new('RGBA', (252, 200)); b = P.box(0, 5)
    assert max(wide_of(t, 22) for t in rule) < 220, rule
    for i, t in enumerate(rule): left(im, 0, 24 + 28 * i, t, 22, BLACK, w=246)
    P.text(0, 5, im, b[0], b[1], wide=500); room(P, 0, 5, 94, 90, 330, 286); room(P, 0, 11, 326, 54, 512, 286)
    menu(P, 0, 6, (START, PRACTICE, QUIT), X); menu(P, 0, 7, (RETRY, QUIT, ERASE), X); menu(P, 0, 30, (RESUME, RETRY, QUIT), X)
    b = P.box(0, 31); menu(P, 0, 31, (START, PRACTICE), (b[0] + 56, b[2] - 56)); b = P.box(0, 32); menu(P, 0, 32, (RESUME,), ((b[0] + b[2]) // 2,))
    p = let('Practicing...', 25, WHITE, [(BLACK, 2)]); P.text(0, 29, p, -p.width // 2, -p.height // 2)
    return P, unit, keys


def xxgam(read, stem):
    P, unit, keys = page(read, stem); ink = tones(P.frame(0, 10)); out = []
    for x, y, w, h, _ in places(P, 0, 10): p = let(unit, 24, ink, [(BLACK, 2)], w=min(74, 262 - x)); out.append((p, x, y + 6 + (6 if unit == 'pts' else 0) + (28 - 6 - p.height) * (unit != 'pts')))
    rows(P, 0, 10, out)
    if stem == 'XXGAM3': b = P.box(0, 9); p = let('m', 28, tones(P.frame(0, 9)), [(BLACK, 2)]); P.text(0, 9, p, b[0] + 4, b[3] - p.height - 4)
    at = places(P, 0, 11); out = []
    for i, (t, (x, y, w, h, _)) in enumerate(zip(['Controls'] + keys, at)):
        im = Image.new('RGBA', (230, 40)); left(im, 2, 26, t, 22, BLACK, w=174); out.append((im, x if i else x, y + h // 2 - 18))
    rows(P, 0, 11, out)
    for t, (*_, j) in zip(('1st', '2nd', '3rd'), places(P, 0, 8)): redraw(P, 0, 8, lambda im, t=t: rank(im, t), [j])
    return P.done()


def rank(im, t):
    """gold plate: the middle, hidden by the old lettering, is made from the columns beside it"""
    a = np.asarray(im).copy(); w = a.shape[1]; l, r = 20, w - 20
    k = a[:, l - 3:l].copy(); m = a[:, r:r + 3].copy()
    for x in range(l, r): a[:, x] = k[:, 1] if x < w // 2 else m[:, 1]
    im = Image.fromarray(a); middle(im, let(t, 26, BLACK, [(WHITE, 2.4)])); return im


def xxgam4(read): P = pair(read, 'XXGAM4_%s.BIN'); menu(P, 0, 1, (RESUME, RETRY, QUIT), (-165, 0, 165)); return P.done()


# --- signals shared by the games ------------------------------------------------------------------------------------------------
GREEN = [(210, 255, 200), (120, 225, 110), (20, 190, 30), (0, 150, 10), (0, 215, 30)]
GOLD = [(255, 255, 235), (255, 250, 90), (255, 235, 0), (255, 190, 0), (240, 120, 10)]


def signal(P, g, a, b, t, ink):
    """one word over two frames that stand side by side"""
    out = [(WHITE, 5.5), ((0, 60, 0), 3.5)] if ink is GREEN else [((255, 245, 90), 6.5), (WHITE, 5), ((50, 45, 0), 3.5)]; p = let(t, 92, ink, out, w=250, font=K); im = Image.new('RGBA', (256, 128)); middle(im, p)
    for n, x in ((a, 0), (b, 128)): redraw(P, g, n, lambda _, x=x: im.crop((x, 0, x + 128, 128)))


def unit(t, ink, w, shadow=None):
    n = len(t) == 1; return let(t, 28 if n else 20, ink, [(BLACK, 2)] if shadow is None or isinstance(shadow, tuple) else [(ink, 2)], w=w, font=B if n else C, shadow=shadow or None)


def units(P, g, L, white=False, flat=False, w=40):
    """units of the counters in the colours of the old ones, or their flat shadows; feet on one line"""
    for n, t in L.items():
        old = P.frame(g, n); b = P.box(g, n)
        if flat: a = np.asarray(old).reshape(-1, 4); c = tuple(int(v) for v in np.median(a[a[:, 3] > 200], 0)[:3]); p = hard(unit(t, c, w, False), c)
        else: p = unit(t, tones(old), w, (2, 2, (225, 225, 225)) if white else None)
        P.text(g, n, p, b[0] + (3 if len(t) == 1 else 0), b[3] - 5 - p.height + (5 if t[-1] == 's' and len(t) > 1 and t != 'guests' or t == 'guests' else 0), wide=99)


SHADOWS = {10: 'm', 11: 's', 12: 'flyers', 13: 'guests', 14: 'pts'}


def game1(read):
    P = pair(read, 'GAME01_%s.BIN'); signal(P, 7, 15, 16, 'Start!', GREEN); signal(P, 7, 17, 18, 'Finish!', GOLD); units(P, 7, {10: 'flyers', 11: 'm', 12: 's'}, True, w=54); room(P, 7, 10, 832, 0, 1024, 128)
    units(P, 9, SHADOWS, flat=True, w=52); room(P, 9, 10, 0, 0, 128, 256); return P.done()


# --- ticket taking --------------------------------------------------------------------------------------------------------------
PLATE = (205, 205, 205)
PLATES = {1: ('Show starts in', 'sec'), 2: ('Tickets taken', ''), 3: ('Today’s date', None), 4: ('Guests / Target', '')}     # None: the date, no unit
FAKES = {27: '• Other tickets', 28: '• Wrong date', 29: '• Wrong floor', 30: '• Wrong title', 31: '• Not a ticket', 32: '• None'}
RANKS = {10: ('Ticket Trainee', (75, 25, 130)), 11: ('Ticket Boss', (0, 165, 235)), 12: ('Ticket Major', (0, 215, 90)), 13: ('Ticket General', (170, 150, 20)), 14: ('Ticket Sage', (225, 0, 0))}


def wide_of(t, size, font=R): return ImageFont.truetype(font, size).getlength(t)


def centred(im, x, y, t, size, ink, w=999, font=R): left(im, x - min(w, wide_of(t, size, font)) / 2, y, t, size, ink, font, w)


def plate(im, t, u):
    w = im.width; im.paste(PLATE + (255,), (16, 8, w - 16, 38)); centred(im, w / 2, 27, t, 16, BLACK, w - 30)
    if u is not None: im.paste(PLATE + (255,), (w - 54, 40, w - 18, 72))
    if u: left(im, w - (44 if u == 'sec' else 72), 64, u, 16, BLACK)


def fakes(im):
    im.paste(PLATE + (255,), (20, 14, 192, 46)); centred(im, 106, 38, 'Fakes:', 24, BLACK); red = im.getpixel((106 - 80, 158)); im.paste(PLATE + (255,), (18, 56, 194, 262)); q = 4; L = Image.new('L', (176 * q, 206 * q)); D = ImageDraw.Draw(L); m = 88 * q, 102 * q; r = 81 * q
    D.ellipse((m[0] - r, m[1] - r, m[0] + r, m[1] + r), outline=255, width=9 * q); k = int(r * .7)
    for s in (1, -1): D.line((m[0] - k, m[1] - k * s, m[0] + k, m[1] + k * s), fill=255, width=8 * q)
    L = L.resize((176, 206), Image.LANCZOS); im.paste((214, 160, 160), (18, 56), L)
    for i, t in enumerate(('BEWARE', 'OF', 'FAKES')): p = let(t, 42, (214, 160, 160), [(PLATE, 4)], font=S, w=168); im.alpha_composite(p, (106 - p.width // 2, 158 - p.height // 2 + (i - 1) * 46))


def gold(im, t):
    im.paste(im.crop((12, 0, 13, 60)).resize((im.width - 28, 60)), (14, 0)); middle(im, let(t, 32, [(70, 70, 70), (10, 10, 10)], [(WHITE, 3)], w=200))


def game2(read):
    P = pair(read, 'GAME02_%s.BIN'); signal(P, 10, 4, 5, 'Start!', GREEN); signal(P, 10, 6, 7, 'Finish!', GOLD)
    for n, (t, u) in PLATES.items(): redraw(P, 7, n, lambda im: plate(im, t, u))
    redraw(P, 7, 26, fakes)
    for n, t in FAKES.items():
        im = Image.new('RGBA', (184, 28)); L = im.copy(); left(L, 3, 21, t, 21, BLACK, w=176); halo = L.getchannel('A').filter(ImageFilter.MaxFilter(3)); im.paste((225, 225, 225, 255), (0, 0), halo); im.alpha_composite(L); redraw(P, 7, n, lambda _: im)
    redraw(P, 10, 0, fresh_like(lambda ink: let('Stage', 37, ink, [(WHITE, 3.5), (BLACK, 2)], w=160, font=K)))
    # month and day stand at -46 and 14, the number of the show at -62 (figures drawn by the program)
    ink = tones(P.frame(10, 1)); blue = lambda t, **k: let(t, 34, ink, [((225, 240, 255), 3.2), ((0, 20, 90), 1.6)], font=K, **k); p = blue('/'); P.text(10, 1, p, -16 - p.width // 2, 43 - p.height // 2)
    for n, t, y in ((2, 'Date', 43), (3, 'Show', 92)): p = blue(t); P.text(10, n, p, -168, y - p.height // 2, wide=99)
    room(P, 10, 1, 260, 408, 512, 512)
    redraw(P, 10, 8, lambda im: gold(im, 'Tickets Taken')); redraw(P, 10, 9, lambda im: gold(im, 'Overall Rank'))
    for n, (t, c) in RANKS.items(): redraw(P, 10, n, fresh_like(lambda ink: let(t, 42, ink, [(WHITE, 3.5), (BLACK, 2)], w=216, font=K, shadow=(3, 3, c))))
    p = let('guests', 38, tones(P.frame(10, 33)), [(WHITE, 3.5), (BLACK, 2)], font=K); P.text(10, 33, p, 72, -52 + 48 - p.height); return P.done()


def fresh_like(f):
    """for redraw: new lettering in the colours of the old, in the middle"""
    def g(im): p = f(tones(im)); im = Image.new('RGBA', im.size); middle(im, p); return im
    return g


# --- the inspection of the Koubu: gold letters, one per kana ----------------------------------------------------------------------
NAMES = {0: ('Sakura', 242), 4: ('Sumire', 242), 7: ('Maria', 242), 10: ('Kanna', 242), 13: ('Iris', 268), 15: ('Kohran', 268), 17: ('Orihime', 268), 19: ('Leni', 268), 21: ('Ogami', 268), 36: ('All Units', 294)}     # frame: (name, where the program puts it)


def gilt(t, ink, w, h, size): p = let(t, size, ink, [((25, 15, 0), 3)], font=S, shadow=(2, 2, (25, 15, 0))); return squeeze(p, min(w, p.width), min(h, p.height))


def game3(read):
    P = pair(read, 'GAME03_%s.BIN'); units(P, 0, {10: 'm', 11: 's'}); units(P, 6, SHADOWS, flat=True, w=52); room(P, 6, 10, 0, 0, 128, 256); none = Image.new('RGBA', (8, 8)); ink = [(255, 255, 240), (255, 248, 170), (255, 225, 60), (205, 145, 20), (255, 230, 110)]; dull = [(255, 252, 240), (225, 205, 165), (150, 115, 65), (205, 170, 110)]
    for n in range(26):
        if n not in NAMES and n != 23: P.text(4, n, none)
    for n, (t, x) in NAMES.items(): p = gilt(t, ink, 230, 60, 50); P.text(4, n, p, 320 - x - p.width // 2, -p.height // 2, wide=500)
    p = gilt('Round', ink, 190, 60, 50); P.text(4, 23, p, 348 - 154 - p.width, -p.height // 2, wide=500); room(P, 4, 0, 0, 0, 512, 512)
    T = Image.fromarray(P.S[5])
    # (word, first cell): the program puts the two cells of a word side by side
    for t, x, y in (('Transport', 0, 280), ('Begins!', 216, 280), ('Complete!', 0, 388), ('Failed...', 216, 388)):
        p = gilt(t, dull if t[0] == 'F' else ink, 198, 80, 72); im = Image.new('RGBA', (208, 104)); middle(im, p)
        for i in 0, 1: T.paste(im.crop((104 * i, 0, 104 * i + 104, 104)), (x + 108 * i, y))
    P.S[5] = np.array(T); return P.done()


# --- the bath -------------------------------------------------------------------------------------------------------------------
def buttons(P, g, a, b):
    """'back to menu' and 'choose your opponent' """
    def back(im): im.paste(im.getpixel((20, 28)), (20, 12, im.width - 20, 44)); centred(im, im.width / 2, 36, TO_MENU, 24, BLACK)
    def pick(im): clean(im, (8, 6, im.width - 8, 42)); shaded(im, PICK, 24, 33)
    redraw(P, g, a, back); redraw(P, g, b, pick)


def clean(im, r, d=16, grow=4):
    """lettering lighter or darker than its row is taken away"""
    c = im.crop(r); a = np.asarray(c).astype(int)[..., :3].mean(2); m = np.median(a, 1)[:, None]; hit = abs(a - m) > d; fill(c, (0, 0, *c.size), lambda _: hit, grow); im.paste(c, r[:2])


def shaded(im, t, size, y, font=R, ink=WHITE, dark=(20, 50, 75), w=None):
    L = Image.new('RGBA', im.size, dark + (0,)); centred(L, im.width / 2 + 2, y + 2, t, size, dark, w or im.width - 20, font); L.putalpha(L.getchannel('A').filter(ImageFilter.GaussianBlur(1))); im.alpha_composite(L); im.alpha_composite(L); centred(im, im.width / 2, y, t, size, ink, w or im.width - 20, font)


def game4(read):
    P = pair(read, 'GAME04%s0.BIN'); P.first[9] = 10; signal(P, 0, 23, 24, 'Start!', GREEN); signal(P, 0, 25, 26, 'Finish!', GOLD); units(P, 0, {12: 'm', 13: 's'}); buttons(P, 9, 1, 2); P.text(0, 20, Image.new('RGBA', (8, 8)))
    cyan = [(200, 255, 255), (0, 230, 255), (0, 185, 255), (0, 100, 230)]
    for n, t, x in ((16, 'G', 186 - 188), (17, 'O', 272 - 285), (18, 'AL', 374 - 359), (19, '!', 462 - 469)):
        p = let(t, 92, cyan, [(WHITE, 7), ((0, 20, 190), 5)], slant=.3, shadow=(4, 4, (45, 80, 100))); p = squeeze(p, p.width, 88 if t == 'AL' else 86)      # the widest piece must be placed first
        P.text(0, n, p, x - p.width // 2, (1 if n == 17 else 5 if n == 19 else 0) - p.height // 2, wide=250)
    return P.done()


# --- cards: Speed ---------------------------------------------------------------------------------------------------------------
PAPER = {(9, 0): 'Let’s go over the\nrules of Speed.', (9, 1): 'First, split one deck of\ncards into the red cards\nand the black cards.', (9, 2): 'Each half is one\nplayer’s draw pile.',
         (9, 3): 'Shuffle your draw pile well\nand turn up four cards as\nyour hand. You’re all set!', (9, 4): 'On “Ready, and...!” each\nplayer turns up one card.\nThese are the center cards.',
         (9, 5): 'Then, as fast as you can, play cards\nfrom your hand that are one higher or\none lower than either center card.', (9, 6): 'This is where you need your\nspeed: it’s the key to the game.',
         (9, 7): 'When you can’t play any card\nin your hand, refill it from\nyour own draw pile.', (9, 8): 'If neither player can play a card,\ncall “Ready, and...!” again and\neach turn up a new center card\nfrom the draw pile.',
         (9, 9): 'If your draw pile is already used up,\nyou may put down any card you like\nfrom your hand as the center card.', (9, 10): 'Keep this up. The first player to\nrun out of cards in hand wins.', (9, 11): 'And that’s all!',
         (10, 0): 'Let’s go over the controls.', (10, 1): 'First, move the cursor with\nthe directional buttons to\nthe card you want to play.', (10, 2): 'Then press the A Button to put\nthe selected card on the table.',
         (10, 3): 'To rearrange your hand, move the cursor to\nthe card you want to move, then hold down\nthe A Button and press left or right on the\ndirectional buttons.',
         (10, 4): 'Put your cards in an order that\nis easy to play: it pays off.', (10, 5): 'And that’s all!'}
MENU = {1: ('Gauntlet Match', 'Gauntlet Match'), 2: ('How to Play', 'How to Play'), 3: ('Controls', 'Controls'), 4: ('Speed with Your Favorite', 'Your Favorite'), 5: ('Card Backs', 'Card Backs'), 6: ('Voices On/Off', 'Voices On/Off'), 7: ('Quit Cards', 'Quit Cards')}
LADIES = 'Sakura\nShin-\nguji', 'Sumire\nKan-\nzaki', 'Maria\nTachi-\nbana', 'Kanna\nKiri-\nshima', 'Iris\nCha-\nteau-\nbriand', 'Kohran\nLi', 'Orihime\nSoletta', 'Leni\nMilch-\nstrasse', 'Kaede\nFujieda'


def paper(im, t, sheet):
    """the old ink is replaced by a clean piece of the same paper"""
    a = np.array(im); hit = Image.fromarray(((a[..., :3].astype(int).mean(2) < 206) * (a[..., 3] > 0) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)); hit = (np.asarray(hit) > 0) & (a[..., 3] > 0); hit[:2] = hit[-2:] = False; hit[:, :2] = hit[:, -2:] = False
    a[hit] = np.pad(sheet, ((0, a.shape[0]), (0, a.shape[1]), (0, 0)), 'symmetric')[:a.shape[0], :a.shape[1]][hit]; im = Image.fromarray(a); w = im.width - 12; L = t.split('\n'); y = 31 + (im.height - 16 - 28 * len(L)) // 2 * (len(L) == 1)
    soft = Image.new('RGBA', im.size, (150, 135, 110, 0)); 
    for i, l in enumerate(L): left(soft, 9, y + 28 * i + 2, l, 21, (150, 135, 110), w=w - 4)
    im.alpha_composite(soft.filter(ImageFilter.GaussianBlur(1)))
    for i, l in enumerate(L): left(im, 7, y + 28 * i, l, 21, (48, 40, 42), w=w - 4)
    return im


def strip(t, red=None):
    """the lettering of an upright name board, a word or half a word per line"""
    def f(im):
        a = np.asarray(im).astype(int); fill(im, (0, 0, *im.size), lambda c: (c.max(-1) < 178) | (c.max(-1) - c.min(-1) > 70), 4); L = t.split('\n'); w = im.width - 4
        z = next(z for z in range(26, 8, -1) if max(ImageFont.truetype(C, z).getlength(l) for l in L) <= w); y = (165 if red else im.height) / 2 + z * .35 - (len(L) - 1) * z * .6
        for k, l in enumerate(L): centred(im, im.width / 2, round(y + k * z * 1.2), l, z, (25, 25, 25), font=C)
    return f


def names(P):
    """card names of the Speed menu: they stood on end beside the cards, now they lie above the upper and below the lower row"""
    a = P.G[6]; T = P.S[P.first[6] + 1]; ink = tones2(T[8:144, 8:120]); T[8:148, 8:136] = 0; assert not T[8:120, 128:256, 3].any(); CARDS = [(-186, -197), (-62, -197), (61, -197), (193, -197), (-131, 107), (0, 107), (131, 107)]
    for n, L in (10, (1, 2, 3, 4, 5, 6, 7)), (19, (1, 2, 3, 5, 6, 7, 4)):
        for q, m in zip(a.frames[n][2:], L):
            k = 7 if (n, m) == (19, 4) else m - 1; p = let('???' if k == 7 else MENU[m][1], 17, ink, [((232, 228, 240), 1)], w=126, font=S); im = Image.new('RGBA', (128, 28)); assert p.height <= 28, m; im.alpha_composite(p, (64 - p.width // 2, 0))
            u, v = k % 2 * 128, 8 + k // 2 * 28; T[v:v + 28, u:u + 128] = np.array(im); x, y = CARDS[m - 1]; a.quads[q][:9] = [128, 28, 64 - x, -y, u, v, u + 128, v + 28, 1]; struct.pack_into('<8h2H', P.a, a.at + a.q + 20 * q, *a.quads[q])


def tones2(im): a = np.asarray(im).reshape(-1, 4); return tuple(int(v) for v in np.percentile(a[a[:, 3] > 200], 25, axis=0)[:3])


def big(P, n, p): P.text(2, n, p, -p.width // 2, 136 - p.height // 2, wide=152)          # the two old quads stood apart


def game5(read):
    P = pair(read, 'GAME05_%s.BIN'); buttons(P, 5, 1, 2); menu(P, 15, 1, (RESUME, RETRY, QUIT), (-165, 0, 165))
    hot = [(255, 235, 40), (255, 170, 0), (255, 60, 0), (235, 0, 0)]; redraw(P, 1, 17, fresh((let('Ready, and...!', 60, hot, [(WHITE, 6), (BLACK, 4)], w=262, font=K), 0, 0)))
    big(P, 1, (let('Victory!', 110, [(255, 252, 235), (255, 225, 130), (240, 165, 30), (250, 200, 90)], [(WHITE, 7), (BLACK, 5)], w=300, font=K)))
    big(P, 2, (let('Defeat...', 110, [(80, 150, 240), (20, 80, 210), (10, 20, 120), (20, 90, 190)], [((200, 205, 215), 7), (BLACK, 5)], w=300, font=K)))
    redraw(P, 2, 9, fresh((let('Draw!', 62, [(190, 255, 180), (0, 215, 40), (0, 130, 20)], [(WHITE, 5), (BLACK, 3.5)], w=262, font=K), 0, 0)))
    empty = P.frame(6, 0)
    for n, (t, _) in MENU.items(): redraw(P, 6, n, lambda im: (im.alpha_composite(empty), shaded(im, t, 25, 35))[2:] or None)
    names(P); P.seen |= {(6, 10), (6, 19)}
    redraw(P, 7, 0, strip('Chal-\nlenger', True), [-1])
    for n, t in enumerate(LADIES, 1): redraw(P, 7, n, strip(t), [-1])
    for n in range(1, 10): redraw(P, 7, 9 + n, fresh((let(str(n), 56, [(255, 90, 70), (255, 0, 0), (215, 0, 0)], [(WHITE, 4.5), (BLACK, 3)], font=B), 0, 0)))
    for n, t in ((0, 'Ask for a Rematch'), (1, 'End the Match')): redraw(P, 8, n, fresh((let(t, 24, WHITE, [(BLACK, 2)], font=R, w=206), 0, 0)))
    sheet = np.asarray(P.frame(10, 3))[74:120, 372:488]; assert sheet[..., :3].mean(2).min() > 195
    for (g, n), t in PAPER.items(): redraw(P, g, n, lambda im: paper(im, t, sheet))
    redraw(P, 14, 0, lambda im: cover(im, P.T[2][1]))
    for i, k in (2, 3), (0, 12): assert (P.T[i][1] == P.T[k][1]).all() and (P.S[i] == P.T[i][1]).all(); P.S[i] = P.S[k].copy()          # sheets that are there twice: the game shows the first one
    return P.done()


def cover(im, cards):
    """title picture: ring and background under the brush letters are rebuilt, the two cards come from the card textures"""
    a = np.array(im); src = a.astype(float); strip = np.concatenate([src[:, 608:638], src[:, 608:638][:, ::-1]], 1); base = np.tile(strip, (1, 11, 1))[:, :640]
    # ring: rings of equal distance from the middle, gaps of the letters bridged along them
    yy, xx = np.mgrid[:480, :640]; X, Y = (xx - 321) / 191, (yy - 231) / 174; rho, th = np.hypot(X, Y), np.arctan2(Y, X); c = src[..., :3]; grey = (np.ptp(c, 2) < 13) & (c.mean(2) > 42) & (c.mean(2) < 125) & ~((xx > 420) & (yy < 100))          # not the logo
    mask = np.asarray(Image.fromarray((grey * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(25))) > 0; R, N = np.linspace(.7, 1.12, 90), 1440; T = np.linspace(-np.pi, np.pi, N, endpoint=False)
    py, px = (231 + 174 * R[:, None] * np.sin(T)).round().astype(int), (321 + 191 * R[:, None] * np.cos(T)).round().astype(int); pol = src[py, px, :3]; bad = mask[py, px]
    for i in range(len(R)):
        k = np.flatnonzero(~bad[i])
        for j in range(3): pol[i, :, j] = np.interp(np.arange(N), k, pol[i, k, j], period=N)
    out = src.copy(); back = pol[((rho - .7) / .42 * 89).round().clip(0, 89).astype(int), ((th + np.pi) / (2 * np.pi) * N).round().astype(int) % N]; zone = mask & (rho > .7) & (rho < 1.12); out[zone, :3] = back[zone]
    lean = xx + (yy - 85) * .35 + 3 * np.sin(yy * 1.3); gap = np.clip((lean - 294) / 9, 0, 1) * np.clip((388 - lean) / 26, 0, 1) * (yy < 120) * (rho > .66); out = out + (base - out) * gap[..., None]          # the brush stroke is open at the top
    edge = np.where((th > -2.5) & (th < -1.35), .80, .87); w = np.clip((rho - edge + .07) / .07, 0, 1)[..., None]; out = base * (1 - w) + out * w; far = mask & (rho >= 1.12) & (xx > 120) & (xx < 520); out[far] = base[far]
    f = src[44:122, 68:158, :3] - base[44:122, 68:158, :3]; f = np.stack([np.asarray(Image.fromarray(f[..., j].astype(np.float32)).resize((270, 234), Image.BICUBIC)) for j in range(3)], 2); s = np.clip((.8 - rho[116:350, 200:470]) / .08, 0, 1)[..., None]; out[116:350, 200:470, :3] += f * s
    out[132:352, 534:602] = base[132:352, 534:602]; out[259:388, 62:106] = base[259:388, 62:106]; old = (xx > 420) & (yy > 30) & (yy < 112) & (rho > 1.13); out[old] = base[old]; out[..., 3] = 255; im = Image.fromarray(out.clip(0, 255).astype(np.uint8))
    im.alpha_composite(og_art_system.flat(og_art_system.soft(og_art_system.series().getchannel('A').filter(ImageFilter.MaxFilter(3)), 1.2, 1.2), (255, 246, 240))); im.alpha_composite(og_art_system.series())
    C2 = Image.fromarray(cards)
    for x, x0, y0 in ((276, 306, 202), (368, 346, 262)): p = C2.crop((x, 232, x + 92, 348)).convert('RGBa').rotate(-15, Image.BICUBIC, expand=True).convert('RGBA'); im.alpha_composite(p, (x0 - p.width // 2, y0 - p.height // 2))
    for t, x, y in (('Card', 300, 176), ('Wars', 345, 300)):
        p = let(t, 128, [(105, 105, 105), (70, 70, 70), (45, 45, 45)], [((255, 70, 60), 7.5), (WHITE, 5)], font=K, w=270, shadow=(3, 4, (150, 110, 100))); im.alpha_composite(p, (x - p.width // 2, y - p.height // 2))
    for t, y in (('Speed', 318), ('Edition', 352)): p = let(t, 34, (45, 45, 50), font=K); im.alpha_composite(p, (82 - p.width // 2, y - p.height // 2))
    for i, t in enumerate(('From the', 'Sakura Wars', 'Revue Show', '“The Scarlet', 'Lizard”')): centred(im, 577, 190 + 22 * i, t, 18, (45, 45, 50), 112, S)
    return im


# --- the demons over Tokyo ------------------------------------------------------------------------------------------------------
def game6(read):
    P = pair(read, 'GAME06_%s.BIN'); P.first[8] = 0          # Pair counts one texture too many: this group draws from the first one
    def labels(im):
        for t, y in (('CHAIN', 185), ('SCORE', 278), ('KOUBU', 372)): im.paste(im.crop((47, y - 14, 57, y + 13)).resize((92, 27)), (55, y - 14)); L = let(t, 24, (35, 32, 30), font=S, shadow=(1, 1, (235, 235, 235))); im.alpha_composite(L, (101 - L.width // 2, y - L.height // 2))
    redraw(P, 0, 0, labels, [0]);
    im = Image.new('RGBA', (340, 88)); middle(im, glowing('Demon Attack!', 66, 334)); cut = 0, 84, 167, 251, 340      # the four cells stand at 260, 341, 426 and 510 and overlap a little
    for n, x in enumerate((0, 81, 166, 248)):
        def f(old): new = Image.new('RGBA', old.size); a, b = cut[n], cut[n + 1]; new.paste(im.crop((a, 0, b, 88)), (a - x, 0)); return new
        redraw(P, 8, n, f)
    redraw(P, 8, 4, fresh((glowing('Imagination Training', 28, 262), 0, 0))); redraw(P, 8, 5, fresh((glowing('Repel them, quickly!', 26, 224), 0, 0))); return P.done()


def glowing(t, size, w):
    im = Image.new('RGBA', (700, 160)); paint(im, (0, 0, 700, 160), t, WHITE, [(BLACK, 2)], glow=(BLACK, 4, 2.5, 1), size=size, font=K); im = im.crop(im.getbbox()); return squeeze(im, w) if im.width > w else im


def cards(read): P = pair(read, 'GAME6_%sC.BIN'); buttons(P, 1, 1, 2); return P.done()


# --- tickets ----------------------------------------------------------------------------------------------------------------------
def inked(im, r, d=16):
    """darker lettering inside r is taken away; -> its colour"""
    c = im.crop(r); a = np.asarray(c).astype(int); l = a[..., :3].mean(2); g = np.asarray(Image.fromarray(l.astype(np.uint8)).filter(ImageFilter.MedianFilter(25))).astype(int); hit = l < g - d; k = np.median(a[l <= np.percentile(l, 4)][:, :3], 0); fill(c, (0, 0, *c.size), lambda _: hit, 3); im.paste(c, r[:2]); return tuple(int(v) for v in k)


def ticket(T, x, y):
    im = T.crop((x, y, x + 320, y + 224)); dash = im.crop((228, 0, 240, 36)); ink = inked(im, (60, 12, 190, 70))
    for r in ((44, 142, 122, 172), (108, 186, 162, 214), (224, 38, 244, 186), (248, 60, 272, 200), (272, 26, 294, 114)): inked(im, r)
    centred(im, 125, 34, 'Imperial Opera Revue', 19, ink, 190); centred(im, 125, 62, 'On Stage', 19, ink); left(im, 62, 165, 'Date', 21, ink); left(im, 113, 208, 'F Seat', 21, ink)
    for i in range(1, 5): im.paste(dash, (228, 36 * i))
    for t, Y in ('Imperial', 48), ('Opera', 63), ('Revue', 78), ('3rd Show', 104), ('Admission', 119), ('Ticket', 134), ('Void if', 166), ('detached', 180): centred(im, 268, Y, t, 13, ink, 48)
    T.paste(im, (x, y))


def titles(T, x):
    cell = lambda i: T.crop((x, 52 * i, x + 156, 52 * i + 52)); red = tones(cell(0).crop((0, 0, 50, 52))); old = [cell(i) for i in range(8)]
    def two(i, a, b, ca, cb, rings, font=S, size=28):
        im = Image.new('RGBA', (156, 52))
        for t, c, y in ((a, ca, 13), (b, cb, 39)): p = let(t, size, c, rings, w=150, font=font); p = squeeze(p, min(152, round(p.width * 1.25)), min(p.height, 27)); im.alpha_composite(p, (78 - p.width // 2, y - p.height // 2))
        T.paste(im, (x, 52 * i))
    edge = [(WHITE, 2.6), (BLACK, 1.6)]; half = lambda i, l, r: tones(old[i].crop((l, 0, r, 52)))
    two(0, 'SCARLET', 'LIZARD', red, red, edge); two(1, 'SCARLET', 'SCORPION', red, red, edge); two(2, 'SCARLET', 'SPIDER', (70, 0, 75), (225, 0, 225), edge); two(3, 'SCARLET', 'SALMON', half(3, 0, 60), half(3, 95, 156), edge)
    thin = [(WHITE, 1.6)]; two(4, 'Scarlet Lizard', 'Samurai', (200, 0, 0), (0, 110, 240), thin, size=25); two(6, 'All for', 'Love', (15, 15, 15), (15, 15, 15), thin)
    im = Image.new('RGBA', (156, 52)); middle(im, let('Wings', 40, (15, 15, 15), thin, font=S)); T.paste(im, (x, 52 * 7))
    im = old[5]; im.paste((255, 0, 0), (5, 5, 78, 46)); im.paste(BLACK, (78, 5, 150, 46))
    for t, c, r, X in (('Scarlet', BLACK, WHITE, 41), ('& Shadow', WHITE, (90, 90, 90), 114)): p = let(t, 25, c, [(r, 1.8)], font=S, w=70); im.alpha_composite(p, (X - p.width // 2, 26 - p.height // 2))
    T.paste(im, (x, 52 * 5))


def tickets(read):
    P = pair(read, 'GM2TCK_%s.BIN')
    for i, Y in ((0, (0, 228)), (1, (0,))):
        T = Image.fromarray(P.S[i])
        for y in Y: ticket(T, 0, y)
        titles(T, 324); P.S[i] = np.array(T)
    return P.done()


def pictures(read):
    out = {}
    for s in PAGES: out[s + '_A.BIN'], out[s + '_B.BIN'] = xxgam(read, s)
    out['XXGAM4_A.BIN'], out['XXGAM4_B.BIN'] = xxgam4(read)
    for s, f in GAMES.items(): out[s % 'A'], out[s % 'B'] = f(read)
    return out


GAMES = {'GAME01_%s.BIN': game1, 'GAME02_%s.BIN': game2, 'GAME03_%s.BIN': game3, 'GAME04%s0.BIN': game4, 'GAME05_%s.BIN': game5, 'GAME06_%s.BIN': game6, 'GAME6_%sC.BIN': cards, 'GM2TCK_%s.BIN': tickets}


def check(read, out):
    os.makedirs('work/ogs', exist_ok=True)
    for f in out: assert len(out[f]) == len(read(f)), f
    for f in out:
        if f.replace('_AC', '_BC').replace('A0.', 'B0.').replace('_A.', '_B.') == f: continue
        b = f.replace('_AC', '_BC').replace('A0.', 'B0.').replace('_A.', '_B.'); O, N = og_adc.Pair(read(f), read(b)), og_adc.Pair(out[f], out[b]); x = y = r = 0; W = 1500; im = Image.new('RGB', (W, 9000), (96, 116, 96)); D = ImageDraw.Draw(im); same = 0
        fix(f, O); fix(f, N)
        for g in range(len(O.G)):
            for n in range(len(O.G[g].frames)):
                if not O.G[g].frames[n]: continue
                p, q = O.frame(g, n), N.frame(g, n); B0, B1 = O.box(g, n), N.box(g, n)
                if B0 == B1 and p.tobytes() == q.tobytes(): same += 1; continue
                assert (g, n) in PAIRS[f].seen | {k[:2] for k in PAIRS[f].new} | SHARED.get(f, set()), (f, g, n)
                w = max(B0[2], B1[2]) - min(B0[0], B1[0]); h = max(B0[3], B1[3]) - min(B0[1], B1[1]); l, t = min(B0[0], B1[0]), min(B0[1], B1[1])
                if x + 2 * w + 12 > W: x = 0; y += r + 14; r = 0
                D.text((x, y), '%d.%d' % (g, n), fill=(255, 255, 0)); im.paste(p, (x + B0[0] - l, y + 12 + B0[1] - t), p); im.paste(q, (x + w + 6 + B1[0] - l, y + 12 + B1[1] - t), q); D.rectangle((x + w + 2, y + 12, x + w + 3, y + 12 + h), fill=(200, 60, 60)); x += 2 * w + 16; r = max(r, h)
        im.crop((0, 0, W, y + r + 14)).save('work/ogs/mini-%s.png' % f.replace('.BIN', '')); print(f, 'unchanged frames', same, 'sheet height', y + r + 14)


SHARED = {'GAME05_A.BIN': {(6, 19)}, 'GAME03_A.BIN': {(5, n) for n in range(50)}, 'GM2TCK_A.BIN': {(0, n) for n in range(14)}}         # same texture cells as a redrawn frame, or drawn straight into the texture


def fix(f, P):
    """groups whose texture Pair does not find"""
    if f == 'GAME06_A.BIN': P.first[7] = P.first[8] = 0
    if f == 'GAME04A0.BIN': P.first[9:] = [10] + [len(P.S)] * (len(P.G) - 10)          # the players come from GM4XXX.AFS


if __name__ == '__main__':
    import ex; from gdi import Gdi
    D = Gdi(ex.disc('og1')); check(D.read, pictures(D.read))
