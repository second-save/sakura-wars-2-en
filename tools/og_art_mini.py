"""Oogami, minigame pictures: rules, controls, menus and record pages (XXGAM*), the games themselves (GAME*), the tickets (GM2TCK).
pictures(read) -> {file name: new bytes}; CLI: check sheets work/ogs/mini-*.png (Japanese left, English right) + self-check"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import og_adc
from sw3_gfx import B, C, G, K, R, S, fill, word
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
    from PIL import ImageFont
    q = 4; f = ImageFont.truetype(font, size * q); n = f.getlength(t) / q; k = min(1, w / n) if w else 1
    m = Image.new('L', (int(n * q) + 8 * q, size * 2 * q)); ImageDraw.Draw(m).text((q, size * 1.4 * q), t, 255, font=f, anchor='ls'); m = m.resize((max(1, round(m.width / q * k)), size * 2), Image.LANCZOS)
    L = Image.new('RGBA', im.size, ink + (0,)); a = Image.new('L', im.size); a.paste(m, (round(x - k), round(y - size * 1.4))); L.putalpha(a); im.alpha_composite(L); return n * k


def turned(t, size, ink, w, **k): return let(t, size, ink, w=w, **k).transpose(Image.ROTATE_270)


def tones(im, n=6):
    """colours of coloured lettering from top to bottom (without its black and white outlines)"""
    a = np.asarray(im).astype(int); on = (a[..., 3] > 200) & (a[..., :3].max(2) - a[..., :3].min(2) > 60) & (a[..., :3].max(2) > 90); y = np.flatnonzero(on.any(1)); e = np.linspace(y[0], y[-1] + 1, n + 1).astype(int)
    return [tuple(int(v) for v in np.median(a[p:q][on[p:q]][:, :3], 0)) for p, q in zip(e, e[1:]) if on[p:q].any()]


def pair(read, f): return og_adc.Pair(read(f % 'A'), read(f % 'B'))


def middle(im, p, x=0, y=0): im.alpha_composite(p, (round(im.width / 2 + x - p.width / 2), round(im.height / 2 + y - p.height / 2)))


def redraw(P, g, n, f, quads=None):
    """f(picture of the frame, or of these quads) paints into it; the picture goes back to where it came from in the textures. blank: f gets an empty picture"""
    a = P.G[g]; F = [a.frames[n][i] for i in quads] if quads else a.frames[n]; Q = [a.quads[q] for q in F]; x0, y0 = min(-q[2] for q in Q), min(-q[3] for q in Q)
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
    for i, (p, x, y) in enumerate(pics): P.text(g, n, p, x, y, keep=set(N) - {i})


def ink_rows(P, g, n): return [(-q[2], -q[3], q[0], q[1]) for q in (P.G[g].quads[i] for i in P.G[g].frames[n])]


# --- rules, controls and record pages -------------------------------------------------------------------------------------------
MOVE = 'Move (up/down)'
PAGES = {
    'XXGAM0': ('The Blazing Flyer Handout', ['Hand out show flyers', 'to the people of the', 'capital with good', 'timing!'], 'flyers', [MOVE, 'Hand out below', 'Hand out above', UNUSED, 'Hand out above']),
    'XXGAM1': ('Thank You Again Tonight, Ticket Taker', ['Send the guests to the', 'right floor and take', 'their show tickets.', 'Watch out for fakes!'], 'guests', ['Send to 2nd floor', 'Send to 1st floor', 'Turn away', 'Turn away']),
    'XXGAM2': ('Showdown in the Bath', ['Hit the soap with your', 'deck brush and shoot it', 'into your opponent’s', 'goal!'], 'pts', [MOVE, 'Shoot', 'Dash', 'Dash', UNUSED]),
    'XXGAM3': ('Koubu Inspection: All Clear', ['Move the panels to', 'guide the Koubu into', 'the hangar within the', 'time limit.'], 'Koubu', ['Move cursor', 'Select panel', 'Koubu dash', UNUSED, UNUSED]),
    'XXGAM5': ('Clear and Overhead Danger', ['Pilot the Koubu and', 'shoot down the horde', 'of demons. Watch out', 'for your own shots, too!'], 'pts', ['Move the Koubu', 'Shoot', UNUSED, UNUSED, UNUSED]),
    'XXGAM6': ('Showdown in the Bath', ['Hit the soap with your', 'deck brush and shoot it', 'into your opponent’s', 'goal! First to score', '3 points wins.'], 'pts', [MOVE, 'Shoot', 'Dash', 'Dash', UNUSED])}


def menu(P, g, n, texts, at):
    """a line of words, each with its middle at x"""
    b = P.box(g, n); im = Image.new('RGBA', (560, 48))
    for t, x in zip(texts, at): p = let(t, 24, BLACK, w=114, font=C if t == ERASE else R); base = let('H', 24, BLACK, font=R).height; im.alpha_composite(p, (280 + x - p.width // 2, 36 - base - (1 if t == 'Quit' else 0)))
    P.text(g, n, im, -280, (b[1] + b[3]) // 2 - 27)


def page(read, stem):
    P = pair(read, stem + '_%s.BIN'); title, rule, unit, keys = PAGES[stem]; X = -165, 0, 165
    p = let(title, 34, BLACK, font=K, w=372); b = P.box(0, 27); P.text(0, 27, p, -p.width // 2, (b[1] + b[3]) // 2 - p.height // 2, wide=500); room(P, 0, 27, 80, 448, 512, 512)
    im = Image.new('RGBA', (252, 200)); b = P.box(0, 5)
    for i, t in enumerate(rule): left(im, 0, 24 + 28 * i, t, 22, BLACK, w=246)
    P.text(0, 5, im, b[0], b[1], wide=500); room(P, 0, 5, 94, 90, 330, 286); room(P, 0, 11, 326, 54, 512, 286)
    menu(P, 0, 6, (START, PRACTICE, QUIT), X); menu(P, 0, 7, (RETRY, QUIT, ERASE), X); menu(P, 0, 30, (RESUME, RETRY, QUIT), X)
    b = P.box(0, 31); menu(P, 0, 31, (START, PRACTICE), (b[0] + 56, b[2] - 56)); b = P.box(0, 32); menu(P, 0, 32, (RESUME,), ((b[0] + b[2]) // 2,))
    p = let('Practicing...', 25, WHITE, [(BLACK, 2)]); P.text(0, 29, p, -p.width // 2, -p.height // 2)
    return P, unit, keys


def xxgam(read, stem):
    P, unit, keys = page(read, stem); ink = tones(P.frame(0, 10)); out = []
    for x, y, w, h in ink_rows(P, 0, 10): p = let(unit, 24, ink, [(BLACK, 2)], w=min(74, 262 - x)); out.append((p, x, y + 6 + (6 if unit == 'pts' else 0) + (28 - 6 - p.height) * (unit != 'pts')))
    rows(P, 0, 10, out)
    if stem == 'XXGAM3': b = P.box(0, 9); p = let('m', 28, tones(P.frame(0, 9)), [(BLACK, 2)]); P.text(0, 9, p, b[0] + 4, b[3] - p.height - 4)
    at = ink_rows(P, 0, 11); out = []
    for i, (t, (x, y, w, h)) in enumerate(zip(['Controls'] + keys, at)):
        im = Image.new('RGBA', (230, 40)); left(im, 2, 26, t, 22, BLACK, w=174); out.append((im, x if i else x, y + h // 2 - 18))
    rows(P, 0, 11, out)
    for j, (t, (x, y, w, h)) in enumerate(zip(('1st', '2nd', '3rd'), ink_rows(P, 0, 8))): redraw(P, 0, 8, lambda im, t=t, j=j: rank(im, t, j), [j])
    return P.done()


def rank(im, t, j):
    """gold plate: the middle, hidden by the old lettering, is made from the columns beside it"""
    a = np.asarray(im).copy(); w = a.shape[1]; c = 13 if j < 2 else 8; l, r = 20, w - 20 
    k = a[:, l - 3:l].copy(); m = a[:, r:r + 3].copy()
    for x in range(l, r): a[:, x] = k[:, 1] if x < w // 2 else m[:, 1]
    im = Image.fromarray(a); middle(im, let(t, 26, BLACK, [(WHITE, 2.4)])); return im


def xxgam4(read): P = pair(read, 'XXGAM4_%s.BIN'); menu(P, 0, 1, (RESUME, RETRY, QUIT), (-165, 0, 165)); return P.done()


# --- signals shared by the games ------------------------------------------------------------------------------------------------
GREEN = [(210, 255, 200), (120, 225, 110), (20, 190, 30), (0, 150, 10), (0, 215, 30)]
GOLD = [(255, 255, 235), (255, 250, 90), (255, 235, 0), (255, 190, 0), (240, 120, 10)]


def signal(P, g, a, b, t, ink):
    """one word over two frames that stand side by side"""
    p = let(t, 92, ink, [(WHITE if ink is GREEN else (255, 245, 90), 6.5), (BLACK, 4)], w=250, font=K); im = Image.new('RGBA', (256, 128)); middle(im, p)
    for n, x in ((a, 0), (b, 128)): redraw(P, g, n, lambda _, x=x: im.crop((x, 0, x + 128, 128)))


def units(P, g, L, white=False, size=28, w=40):
    """units of the counters, in the colours of the old ones; feet on one line"""
    for n, t in L.items():
        old = P.frame(g, n); b = P.box(g, n); ink = tones(old); p = let(t, size if len(t) == 1 else 17, ink, [(BLACK, 2)], w=w, font=B if len(t) == 1 else C, shadow=(2, 2, (225, 225, 225)) if white else None)
        P.text(g, n, p, -p.width // 2 if len(t) > 1 else b[0] + 3, b[3] - 5 - p.height + (4 if 'y' in t else 0))


def game1(read):
    P = pair(read, 'GAME01_%s.BIN'); signal(P, 7, 15, 16, 'Start!', GREEN); signal(P, 7, 17, 18, 'Finish!', GOLD); U = {10: 'flyers', 11: 'm', 12: 's'}; units(P, 7, U, True)
    for n, t in {10: 'm', 11: 's', 12: 'flyers', 13: 'guests', 14: 'pts'}.items(): shade(P, 9, n, t)
    return P.done()


def shade(P, g, n, t):
    """flat shadow under a unit, same place as the unit"""
    c = tuple(int(v) for v in np.median(np.asarray(P.frame(g, n)).reshape(-1, 4)[np.asarray(P.frame(g, n))[..., 3].ravel() > 200], 0)[:3]); b = P.box(g, n)
    p = let(t, 28 if len(t) == 1 else 17, c, [(c, 2)], w=40, font=B if len(t) == 1 else C); P.text(g, n, p, -p.width // 2 if len(t) > 1 else b[0] + 3, b[3] - 5 - p.height + (4 if 'y' in t else 0))


PLATES = {1: ('Show starts in', ['sec']), 2: ('Tickets taken', []), 3: ('Today’s date', ['/']), 4: ('Target', ['/', 'guests'])}
FAKES = {27: '· Other tickets', 28: '· Wrong date', 29: '· Wrong floor', 30: '· Wrong title', 31: '· Not a ticket', 32: '· None'}
RANKS = {10: 'Ticket Trainee', 11: 'Ticket Boss', 12: 'Ticket Major', 13: 'Ticket General', 14: 'Ticket Sage'}


def erased(im, r, dark=150):
    c = im.crop(r); fill(c, (0, 0, *c.size), lambda a: a.max(-1) < dark, 3); im.paste(c, r[:2])


def game2(read):
    P = pair(read, 'GAME02_%s.BIN'); signal(P, 10, 4, 5, 'Start!', GREEN); signal(P, 10, 6, 7, 'Finish!', GOLD)
    for n, (t, u) in PLATES.items():
        def f(im):
            w = im.width; erased(im, (14, 10, w - 14, 34)); left(im, w / 2 - min(w - 28, G_len(t, 16)) / 2, 27, t, 16, BLACK, w=w - 28)
            if n != 3 and n != 4: erased(im, (w - 50, 38, w - 14, 70))
            if n == 4: erased(im, (w - 50, 38, w - 14, 70)); left(im, w - 62, 66, 'guests', 16, BLACK, w=48)
            if n == 1: left(im, w - 43, 66, 'sec', 16, BLACK)
        redraw(P, 7, n, f)
    def fakes(im):
        erased(im, (20, 14, 192, 46)); left(im, 106 - G_len('Fakes:', 24) / 2, 38, 'Fakes:', 24, BLACK)
    redraw(P, 7, 26, fakes); redraw(P, 7, 26, seal(P))
    for n, t in FAKES.items():
        im = Image.new('RGBA', (184, 28)); p = let(t, 22, BLACK, [((235, 235, 235), 1.6)], font=R, w=180); h = let('H', 22, BLACK, [((235, 235, 235), 1.6)], font=R).height; im.alpha_composite(p, (1, 3)); redraw(P, 7, n, lambda _: im)
    return P.done()


def G_len(t, size, font=R):
    from PIL import ImageFont
    return ImageFont.truetype(font, size).getlength(t)


def seal(P): return lambda im: im


PICTURES = {}


def pictures(read):
    out = {}
    for s in PAGES: out[s + '_A.BIN'], out[s + '_B.BIN'] = xxgam(read, s)
    out['XXGAM4_A.BIN'], out['XXGAM4_B.BIN'] = xxgam4(read)
    for s, f in GAMES.items(): out[s % 'A'], out[s % 'B'] = f(read)
    return out


GAMES = {'GAME01_%s.BIN': game1, 'GAME02_%s.BIN': game2}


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
                assert (g, n) in TOUCHED.get(f, ()) or f not in TOUCHED, (f, g, n)
                w = max(B0[2], B1[2]) - min(B0[0], B1[0]); h = max(B0[3], B1[3]) - min(B0[1], B1[1]); l, t = min(B0[0], B1[0]), min(B0[1], B1[1])
                if x + 2 * w + 12 > W: x = 0; y += r + 14; r = 0
                D.text((x, y), '%d.%d' % (g, n), fill=(255, 255, 0)); im.paste(p, (x + B0[0] - l, y + 12 + B0[1] - t), p); im.paste(q, (x + w + 6 + B1[0] - l, y + 12 + B1[1] - t), q); D.rectangle((x + w + 2, y + 12, x + w + 3, y + 12 + h), fill=(200, 60, 60)); x += 2 * w + 16; r = max(r, h)
        im.crop((0, 0, W, y + r + 14)).save('work/ogs/mini-%s.png' % f.replace('.BIN', '')); print(f, 'unchanged frames', same, 'sheet height', y + r + 14)


TOUCHED = {}


def fix(f, P): pass


if __name__ == '__main__':
    import ex; from gdi import Gdi
    D = Gdi(ex.disc('og1')); check(D.read, pictures(D.read))
