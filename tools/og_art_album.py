"""Oogami: the album part of the disc in English (menus DTBxxxA0/B0.BIN, bromides and pages of the play's script in DTBXXX.AFS).
pictures(read) -> {file name: new bytes}. The words of the script: text/og/playscript.txt.
Script pages are 1024x512 and scroll sideways over a window of 512x480 that starts at the RIGHT half, so column 1 of a page is its right half, column 2 its left half.
CLI: og_art_album.py -> check sheets work/ogs/album-*.png"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import og_adc
import sw3_pic
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R, S, K, C = ['%s/fonts/%s.ttf' % (ROOT, f) for f in ('MPLUSRounded1c-Medium', 'DMSerifDisplay-Regular', 'KaushanScript-Regular', 'AsapCondensed-Medium')]
CLEAR = (0, 0, 0, 0)
# group -> its texture in the B file; the number past the end = picture lies in DTBXXX.AFS
FIRST = {'ALB': [3, 3, 0, 1, 2], 'BOK': [0, 1, 2, 3], 'BRM': [0, 1, 2, 3], 'GDS': [0, 1, 2] + [3] * 10, 'SGN': [0, 1, 2]}


def font(f, z): return ImageFont.truetype(f, z)


def mask(t, f, z, width=None, gap=0):
    """lettering as an L picture cut to the baseline box; narrowed when wider than width; gap = extra space between letters"""
    F = font(f, z); up, dn = F.getmetrics(); x = 4; im = Image.new('L', (int(F.getlength(t) + gap * len(t)) + 12, up + dn + 4)); D = ImageDraw.Draw(im)
    if gap:
        for c in t: D.text((x, 2), c, 255, F); x += F.getlength(c) + gap
    else: D.text((x, 2), t, 255, F)
    b = im.getbbox(); im = im.crop((b[0], 0, b[2], im.height))
    return im.resize((width, im.height), Image.LANCZOS) if width and im.width > width else im


def hard(im): a = np.array(im); a[..., 3] = np.where(a[..., 3] > 110, 255, 0); return Image.fromarray(a)


def label(t, f, z, fill=(0, 0, 0), edge=(255, 255, 255), width=None):
    """lettering with an outline of one dot; the palettes know no half transparent dots"""
    m = mask(t, f, z, width and width - 4); m = np.pad(np.asarray(m), 2); o = np.asarray(Image.fromarray(m).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MaxFilter(3)) if edge == (255, 255, 255) else Image.fromarray(m).filter(ImageFilter.MaxFilter(3)))
    k = m[..., None] / 255; rgb = np.array(fill) * k + np.array(edge) * (1 - k); return hard(Image.fromarray(np.dstack([rgb, o]).astype(np.uint8)))


def blur(a, r):
    x = np.arange(-3 * r, 3 * r + 1); g = np.exp(-x * x / (2 * r * r)); g /= g.sum()
    for ax in 0, 1: a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r, 'edge'), g, 'valid'), ax, a)
    return a


def heal(im, rect, bad, r=5):
    """fills the dots `bad` (bool array of the rect) of an RGBA array from what lies around them: smooth colour + the grain of the paper"""
    x, y, X, Y = rect; a = im[y:Y, x:X, :3].astype(float); ok = 1. - bad; w = blur(ok, r); W = blur(ok, 4 * r); low = np.dstack([np.where(w > .15, blur(a[..., c] * ok, r) / np.maximum(w, 1e-6), blur(a[..., c] * ok, 4 * r) / np.maximum(W, 1e-6)) for c in range(3)])
    rest = np.where(bad[..., None], 0, a - low); hole = bad.copy(); fine = ~bad & (np.abs(rest).max(2) < 12); grain = np.zeros_like(a)
    for d in ((0, 29), (0, -29), (31, 0), (-31, 0), (43, 37), (-43, -37), (17, 0), (0, 13), (61, 11), (-11, 71)):
        s = np.roll(rest, d, (0, 1)); g = np.roll(fine, d, (0, 1)) & hole; grain[g] = s[g]; hole &= ~g
    im[y:Y, x:X, :3] = np.where(bad[..., None], np.clip(low + grain, 0, 255), a)


def grow(b, n):
    m = Image.fromarray((b * 255).astype(np.uint8))
    for _ in range(n): m = m.filter(ImageFilter.MaxFilter(3))
    return np.asarray(m) > 0


def unlike(im, rect, limit, r=14, n=2):
    """dots that differ from the paper of the rect (its median colour nearby)"""
    x, y, X, Y = rect; a = im[y:Y, x:X, :3].astype(int); return grow(np.abs(a - np.median(a.reshape(-1, 3), 0)).max(2) > limit, n)


def lay(im, m, x, y, fill, shade=None, lift=None):
    """lettering m (L picture) on the RGBA array im; fill = colour or (top, bottom); shade, lift = (dx, dy, colour, strength, softness) under / over it"""
    h, w = m.height, m.width; F = np.array(fill, float); F = F[None, None] if F.ndim == 1 else F[0] + (F[1] - F[0]) * np.linspace(0, 1, h)[:, None, None]
    for s in [shade, lift]:
        if not s: continue
        dx, dy, c, k, soft = s; p = 3 * soft + 2; q = Image.fromarray(np.pad(np.asarray(m), p)); q = np.asarray(q.filter(ImageFilter.GaussianBlur(soft)) if soft else q)[..., None] / 255 * k; Y, X = y + dy - p, x + dx - p
        y0, x0 = max(0, -Y), max(0, -X); T = im[Y + y0:Y + q.shape[0], X + x0:X + q.shape[1], :3]; q = q[y0:y0 + T.shape[0], x0:x0 + T.shape[1]]; T[:] = T * (1 - q) + np.array(c) * q
    a = np.asarray(m)[..., None] / 255; T = im[y:y + h, x:x + w, :3]; T[:] = T * (1 - a) + F * a


def turned(m): return m.rotate(-90, expand=True)


def ink(m): return m.crop(m.getbbox())


def pair(read, n):
    P = og_adc.Pair(read('DTB%sA0.BIN' % n), read('DTB%sB0.BIN' % n)); assert len(P.S) == max(FIRST[n][:3] + [0]) + 1 or len(P.S) in FIRST[n]; P.first = FIRST[n]; return P


def prompt(im, x, y, w, t, z=24):
    """one line in the message bar: painted over the old one (its strip is 32 high)"""
    im[y:y + 32, x:x + w] = 0; l = np.asarray(label(t, R, z, width=w))[5:37]; im[y:y + len(l), x:x + l.shape[1]] = l


def bar(P, g, n, t):
    """name in the message bar: same height and left edge as the prompt"""
    P.text(g, n, label(t, R, 24, width=250), P.box(g, n)[0], 107)


# --- the menus ------------------------------------------------------------------------------------------------------------------
CAST = ['Sakura Shinguji', 'Sumire Kanzaki', 'Maria Tachibana', 'Kanna Kirishima', 'Iris', 'Kohran Li', 'Orihime Soletta', 'Leni']
SCENES = ['Warm-Up', 'Act I, Scene 1|Grand Imperial Theater Stage', 'Act I, Scene 2|Inside the Theater', 'Act I, Scene 3|Theater Backstage', "Act I, Scene 4|Theater Manager's Office", "Act I, Scene 5|Sumire's Room & Hallway",
          'Act I, Scene 6|Asakusa Rokku', 'Intermission Show', 'Act II, Scene 1|Asakusa Back Alley', "Act II, Scene 2|Sumire's Room", 'Act II, Scene 3|Inside the Theater', 'Act II, Scene 4|Asakusa',
          'Act II, Scene 5|The Scarlet Lizard Play', 'Grand Finale', 'Curtain Call']
SCRIPT_PAGES = [1, 2, 5, 11, 13, 20, 27, 33, 34, 39, 42, 48, 54, 62]


def album(P):
    im = P.S[0]; r = (145, 18, 475, 57); heal(im, r, unlike(im, r, 16, n=4)); m = ink(mask('"The Scarlet Lizard" Stage Album', S, 27, 330)); lay(im, m, 308 - m.width // 2, 26, ((205, 192, 148), (150, 138, 92)), (2, 2, (6, 10, 28), .9, 1), (0, 0, (120, 118, 120), .35, 2))
    for y, t in (416, 'Back 10'), (448, 'Ahead 10'):
        im[y + 4:y + 24, 650:750, :3] = im[y + 4:y + 24, 648:650, :3].mean(1, keepdims=True); m = ink(mask(t, R, 19)); lay(im, m, 700 - m.width // 2, y + 14 - ink(mask('B', R, 19)).height // 2, (62, 62, 58), (1, 1, (205, 205, 200), .8, 0))
    im[478:498, 864:888] = 0                                              # "/100" needs no word for page
    prompt(im, 0, 472, 428, 'Choose a scene to see its photos.')
    blue = dict(fill=(255, 255, 255), edge=(65, 65, 197))
    for n, t in enumerate(SCENES):
        q = Image.new('RGBA', (504, 24)); a, _, b = t.partition('|')
        for s, x in (a, 50), (b, 164):
            for w in s.split(): l = label(w, C, 18, **blue); q.alpha_composite(l, (x, 0)); x += l.width + 5      # equal words share their place in the texture
        F = [P.G[4].quads[k] for k in P.G[4].frames[n]]; num = [k for k, f in enumerate(F) if f[0] == 16]; l = label('p.', C, 18, **blue)      # the figures stay, 'p.' goes before them
        q.alpha_composite(l, (252 + min(-F[k][2] for k in num) - l.width - 1, 0)); P.text(4, n, q, -252, -15, keep=(0, 1, *num))
    P.G[4].quads[P.G[4].frames[0][3]][4:8] = 0, 0, 256, 153                 # the blank dots between the old letters are free, too (only letters above row 153)
    P.text(4, 26, Image.new('RGBA', (8, 8)), keep=(1, 2, 3, 4))


def script_menu(P):
    im = P.S[0]; y = np.arange(82, 338)
    im[82:338, 453:493, :3] = np.stack([np.interp(y, (84, 195, 337), k) for k in ((18, 65, 16), (18, 65, 16), (142, 255, 137))], 1)[:, None]          # the banner is a gradient from top to bottom
    m = np.pad(np.asarray(turned(ink(mask('The Scarlet Lizard: Script Contents', S, 25, 318)))), 6); m = Image.fromarray(m); x, y = 473 - m.width // 2, 208 - m.height // 2
    lay(im, m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.3)), x, y, (255, 255, 255)); lay(im, m, x, y, (0, 0, 0))
    for x, t in (653, 'L   Next Page'), (677, 'R   Previous'):
        r = (x, 118, x + 19, 242); heal(im, r, unlike(im, r, 30, n=2), 4); m = turned(ink(mask(t, R, 17, 118))); lay(im, m, x + 9 - m.width // 2, 121, (24, 24, 28))
    prompt(im, 0, 472, 428, 'Choose a page to start reading.')
    contents(P)


def contents(P):
    """the list of scenes: columns of 24 dots, too narrow for words side by side -> lines turned by 90 degrees; group 2 has its texture to itself, so it is packed anew"""
    a = P.G[2]; T = np.zeros_like(P.S[2]); at = {}; free = [[0, 0, 256, 256]]
    def put(t, turn=True):
        if t not in at:
            l = label(t, C, 17 if turn else 18); l = np.array(l.rotate(-90, expand=True) if turn else l); ys, xs = np.nonzero(l[..., 3]); at[t] = l[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        return at[t]
    J = []
    for n, (t, p) in enumerate(zip([s for s in SCENES[:-1]], SCRIPT_PAGES)):
        t = 'The House Before the Show' if n == 0 else t; L = t.split('|'); L += [''] * (2 - len(L)); y, Q = -169, []
        for w in re.findall(r'Act I+,|Scene \d|.+', L[0]): Q.append((w.strip(), 0 if L[1] else 1, y)); y += put(w.strip()).shape[0] + 5
        if L[1]: Q.append((L[1], 2, -169))
        Q.append(('p.', 1, 158)); y = 158 + put('p.').shape[0] + 4
        for c in str(p): Q.append((c + '>', 1, y)); y += 9
        J.append((n, Q))
    for n, Q in J:
        for w, _, _ in Q:
            if w[-1] != '>': put(w)
    for w in {w for _, Q in J for w, _, _ in Q if w[-1] == '>'}: l = np.array(label(w[0], C, 17).rotate(-90, expand=True)); ys, xs = np.nonzero(l[..., 3]); at[w] = l[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    for d in '0123456789/': put(d, False)
    pos = {}
    for w in sorted(at, key=lambda w: -at[w].shape[0]):                   # columns, longest piece first, each into the first column with room
        h, b = at[w].shape[:2]
        for col in free:
            if col[1] + h <= 256 and (col[1] == 0 or b <= col[2]): break
        else: raise ValueError(w)
        if col[1] == 0: col[2] = b; free.append([col[0] + b + 1, 0, 256, 256]) if col[0] + b < 256 else None
        assert col[0] + b <= 256, w
        T[col[1]:col[1] + h, col[0]:col[0] + b] = at[w]; pos[w] = col[0], col[1], b, h; col[1] += h + 1
    P.S[2] = T
    def quads(n, L):
        F = a.frames[n]; assert len(L) <= len(F), (n, len(L), len(F))
        for k, q in enumerate(F):
            Q = a.quads[q]
            if k < len(L): (u, v, w, h), x, y = pos[L[k][0]], *L[k][1:]; Q[:9] = [w, h, -x, -y, u, v, u + w, v + h, 0]
            else: Q[:2] = [0, 0]
            struct.pack_into('<8h2H', P.a, a.at + a.q + 20 * q, *Q)
    for n, Q in J: quads(n, [(w, {0: -1, 1: -pos[w][2] // 2, 2: -pos[w][2] - 2}[s], y) for w, s, y in Q])
    for k, d in enumerate('0123456789/'): w, h = pos[d][2:]; quads(14 + k, [(d, -(w // 2), -(h // 2))])


def side(P, title, sub, top, low, rect, rect2):
    """upright panel at the left of bromides and autographs: title and line above it, turned by 90 degrees"""
    im = P.S[0]
    old = np.zeros(im.shape[:2], bool); r = (23, 30, 143, 372)
    for x, y, X, Y in (rect, rect2): old[y:Y, x:X] = im[y:Y, x:X, 1] < 145                 # the emblem behind the words is lighter than that
    heal(im, r, grow(old, 5)[r[1]:r[3], r[0]:r[2]], 6)
    kw = lambda z: ((2, 2, (110, 90, 60), .55, 1), (-1, -1, (40, 16, 8), .8, 0))
    for t, f, z, x, w in (title, S, 45, 70, 318), (sub, S, 17, 115, 300):
        m = ink(mask(t, f, z, w)); g = turned(m); h = g.height; lay(im, g, x - g.width // 2, 198 - h // 2, (top, low), *kw(z))


def bromides(P):
    side(P, 'Theater Bromides', 'Sakura Wars Revue Show "The Scarlet Lizard"', (204, 120, 16), (130, 48, 8), (36, 30, 101, 366), (102, 42, 129, 326)); names(P)


def names(P, plates=False):
    for n, t in enumerate(CAST + ([] if plates else ['Kaede Fujieda'])): bar(P, 0, 10 + n, t)
    prompt(P.S[0], 236, 432, 352, 'Choose a cast member.'); P.G[0].quads[P.G[0].frames[10][0]][4:8] = 130, 66, 254, 172      # the whole block of names is free
    if not plates:
        for n in 1, 2, 3: P.text(0, 18 + n, label('Photo %d' % n, R, 22, width=72), 162, 110)


def autographs(P):
    side(P, 'Flower Division Autographs', 'Sakura Wars Revue Show "The Scarlet Lizard"', (214, 60, 60), (190, 0, 190), (36, 34, 101, 362), (102, 46, 129, 332)); names(P, True); im = P.S[0]; a = P.G[0]
    for n, t in enumerate(CAST[:4] + ['Iris Chateaubriand', 'Kohran Li', 'Orihime Soletta', 'Leni Milchstrasse']):
        for k, c in (18, (40, 36, 36)), (26, (226, 20, 20)):
            q = a.quads[a.frames[k + n][0]]; x, y, X, Y = q[4] * 4, q[5] * 2, q[6] * 4, q[7] * 2; r = (x, y, X, Y); s = im[y:Y, x:X].copy(); red = s[..., 0].astype(int) - s[..., 1] > 60; bad = grow((s[..., :3].max(2) < 175) | red, 2); heal(im, r, bad, 5)
            im[y:Y, x:X, 3] = s[..., 3]; m = ink(mask(t, S, 19, X - x - 4)); lay(im, m, (x + X) // 2 - m.width // 2, y + 5, c)


GOODS = ['Show Poster', 'Phone Cards (Set of 2)', 'Teacup', 'Bath Bucket', 'Hand Towel', 'Drawstring Pouch', 'Menko Cards (Set of 10)', 'Paper Fans (10 Designs)', 'T-Shirt (Regular)', 'T-Shirt (Final Day Only)']


def goods(P):
    im = P.S[0]; green = ((40, 150, 104), (0, 66, 44)); cut = ((1, 1, (150, 200, 180), .8, 1), (-1, -1, (0, 40, 26), .7, 0))
    for r, t, z, w, y, gap in ((110, 22, 410, 44), 'Sakura Wars Revue Show "The Scarlet Lizard"', 17, 330, 26, 0), ((66, 44, 450, 84), 'Scarlet Lizard Goods', 36, 380, 50, 3):
        heal(im, r, unlike(im, r, 26, n=3)); m = ink(mask(t, S, z, w, gap)); lay(im, m, 258 - m.width // 2, y, green, *cut)
    r = (145, 396, 370, 416); heal(im, r, unlike(im, r, 14, n=2)); m = ink(mask('Imperial Opera Revue', S, 14, None, 4)); lay(im, m, 258 - m.width // 2, 401, (243, 178, 170))
    for n, t in enumerate(GOODS):
        y = 116 + 36 * n; P.S[1][y:y + 32, 36:400] = 0; l = np.asarray(label(t, R, 24, width=358))[5:37]; P.S[1][y:y + len(l), 41:41 + l.shape[1]] = l


MENUS = {'ALB': album, 'BOK': script_menu, 'BRM': bromides, 'SGN': autographs, 'GDS': goods}


# --- DTBXXX.AFS -----------------------------------------------------------------------------------------------------------------
# name laid over the first bromide: member, name, x of the middle, y0, y1 (area of the Japanese)
BROMIDES = [(168, 'Sakura Shinguji', 225, 138, 332), (169, 'Sumire Kanzaki', 35, 148, 310), (170, 'Maria Tachibana', 29, 84, 338), (171, 'Kanna Kirishima', 238, 40, 197), (172, 'Iris', 39, 150, 277), (173, 'Kohran Li', 236, 14, 132),
            (174, 'Orihime Soletta', 38, 58, 282), (175, 'Leni', 37, 64, 136), (176, 'Kaede Fujieda', 45, 128, 288)]


def name_on_photo(im, t, cx, y0, y1):
    r = (cx - 14, y0, cx + 14, y1); x, y, X, Y = r; heal(im, r, grow(im[y:Y, x:X, :3].max(2) < 165, 2), 4); m = turned(ink(mask(t, K, 23, y1 - y0))); lay(im, m, cx - m.width // 2, (y0 + y1) // 2 - m.height // 2, (16, 14, 16))


def pages():
    """[[(kind, words)]] of the 68 pages"""
    o = []
    for l in open(ROOT + '/text/og/playscript.txt', encoding='utf-8').read().split('\n'):
        if l.startswith('# ') or (not o and not l.startswith('#')): continue
        if l.startswith('#'): assert int(l[1:]) == len(o); o.append([]); continue
        if not l: o[-1].append(('', '')); continue
        if l[0] in '@-^~%': o[-1].append((l[0], l[1:])); continue
        w, _, t = l.partition(': '); assert _ or l[0] == ':', l
        o[-1].append((':' + w, t)) if not l.startswith(': ') else o[-1].append((':', l[2:]))
    for p in o:
        while p and p[-1][0] == '': p.pop()
    return o


def flow(P, z):
    """page -> lines [(kind, height, [(x, words)], rule beside it)]"""
    F = font(C, z); H = z + 1; o = []; last = ''; two = max([230] + [F.getlength(t.partition(' |')[0]) for k, t in P if k == '~' and ' |' in t]) + 56
    def wrap(t, w):
        L = ['']
        for x in t.split(' '):
            if L[-1] and F.getlength(L[-1] + ' ' + x) > w: L.append(x)
            else: L[-1] += (' ' if L[-1] else '') + x
        return L
    for k, t in P:
        c = k[:1]
        if o and c and last and (c != last and {c, last} != {'^', '~'}): o.append(('gap', 7 if {c, last} <= {'-', ':'} else 10, [], c in '-:' and last in '-:'))
        if c == '': o.append(('gap', H // 2, [], False)); last = c; continue
        if c == '@': o += [('head', H + 1, [(16, l)], False) for l in wrap('< ' + t + ' >', 480)] + [('gap', 4, [], False)]
        elif c == '^': o += [('head', H, [(16 if not i else 30, l)], False) for i, l in enumerate(wrap('♪ ' + t, 470))]
        elif c == '%': o += [('text', H, [(16, l)], False) for l in wrap(t, 480)] + [('gap', 5, [], False)]
        elif c == '~':
            a, _, b = (t + ' ').partition(' | '); a = a.rstrip(); ind = len(a) - len(a.lstrip()); W = wrap(a.lstrip(), 440) if not _ else [a.strip()]
            for i, l in enumerate(W): o.append(('head' if t[0] == '(' and t[-1] == ')' else 'text', H, [(40 + 5 * ind + 16 * (i > 0), l)] + ([(two, b.strip())] if _ else []), False))
        elif c == '-': o += [('text', H, [(132, l)], True) for l in wrap(t, 364)]
        else:
            n = k[1:].replace(', ', ',\n').split('\n') if k[1:] else []; L = wrap(t, 382)
            for i in range(max(len(n), len(L))): o.append(('text', H, [(14, x) for x in n[i:i + 1]] + [(114, x) for x in L[i:i + 1]], True))
        last = c
    return o


TOP, BOTTOM = 46, 474


def columns(L):
    """the two columns, or None when they don't fit"""
    cols, y = [[]], TOP
    for i, l in enumerate(L):
        j = i
        while L[j][0] == 'head' and j + 1 < len(L) or L[j][0] == 'gap' and i < j < len(L) - 1: j += 1      # headings stay with what follows them
        need = sum(x[1] for x in L[i:j + 1])
        if y + need > BOTTOM: cols.append([]); y = TOP
        if l[0] == 'gap' and not cols[-1]: continue
        cols[-1].append((y, l)); y += l[1]
    return cols if len(cols) < 3 else None


def script_page(P):
    """page -> L picture 1024x512, size of the letters"""
    for z in (22, 21, 20, 19, 18, 17, 16):
        if cols := columns(flow(P, z)): break
    else: raise ValueError('page too long: %r' % (P[0],))
    im = Image.new('L', (1024, 512)); D = ImageDraw.Draw(im); F = font(C, z); N = font(R, z)
    for c, col in enumerate(cols):
        X = 512 - 512 * c
        for y, (kind, high, W, rule) in col:
            if rule: D.line((X + 107, y, X + 107, y + high), 150)
            for x, t in W:
                if t.startswith('♪'): D.text((X + x - 4, y - 5), '♪', 255, N); x += 14; t = t[2:]
                assert X + x + F.getlength(t) <= X + 504, t
                f, h = F, 0
                while x == 14 and rule and f.getlength(t) > 90: h += 1; f = font(C, z - h)      # long names of speakers
                D.text((X + x, y - 1 + h), t, 255, f)
    return im, z


def afs(d):
    d = bytearray(d); at = lambda i: struct.unpack_from('<I', d, 8 + 8 * i)[0]
    for i, *k in BROMIDES:
        t = at(i) + 0xb0; assert d[t:t + 4] == b'PVRT'; im = og_adc.tex(d, t).copy(); name_on_photo(im, *k); og_adc.encode(d, t, im)
    for i, p in enumerate(pages()):
        t = at(100 + i) + 0x50; assert d[t:t + 4] == b'PVRT' and d[t + 0x40010:t + 0x40014] == b'PVPL'
        a = np.asarray(script_page(p)[0]); og_adc.encode(d, t, np.dstack([a, a, a, a * 0 + 255]), np.frombuffer(bytes(d[t + 0x40020:t + 0x40040]), '<u2'))
    return bytes(d)


def pictures(read):
    o = {}
    for n, f in MENUS.items(): P = pair(read, n); f(P); o['DTB%sA0.BIN' % n], o['DTB%sB0.BIN' % n] = P.done()
    o['DTBXXX.AFS'] = afs(read('DTBXXX.AFS')); return o


# --- check ----------------------------------------------------------------------------------------------------------------------
TOUCHED = {'ALB': {(2, n) for n in (0, 6, 7, 12, 23)} | {(4, n) for n in (*range(15), 26)}, 'BOK': {(0, n) for n in (0, 9, 10, 11)} | {(2, n) for n in range(25)}, 'BRM': {(0, 0)} | {(0, n) for n in range(9, 22)}, 'SGN': {(0, 0)} | {(0, n) for n in range(9, 34)},
           'GDS': {(0, 0)} | {(1, n) for n in range(2, 12)}}


def check():
    read = lambda n: open('%s/work/og1/%s' % (ROOT, n), 'rb').read(); N = pictures(read); os.makedirs(ROOT + '/work/ogs', exist_ok=True)
    for f, d in N.items(): assert len(d) == len(read(f)), f
    for n in MENUS:
        A, B = pair(read, n), pair(N.__getitem__, n); im = Image.new('RGB', (1330, 6000), (96, 116, 140)); y = 0
        for g, G in enumerate(A.G):
            for k in range(G.nf):
                if A.first[g] >= len(A.S) or not G.frames[k]: continue
                a, b = A.frame(g, k), B.frame(g, k)
                if (g, k) not in TOUCHED[n]: assert a.tobytes() == b.tobytes(), (n, g, k); continue
                ImageDraw.Draw(im).text((0, y), '%d.%d' % (g, k), fill=(255, 255, 0)); p, q = A.box(g, k), B.box(g, k); x0, y0 = min(p[0], q[0]), min(p[1], q[1])
                im.paste(a, (25 + p[0] - x0, y + p[1] - y0), a); im.paste(b, (680 + q[0] - x0, y + q[1] - y0), b); y += max(p[3], q[3]) - y0 + 3
        im.crop((0, 0, 1330, y)).save('%s/work/ogs/album-%s.png' % (ROOT, n))
    old, new = read('DTBXXX.AFS'), N['DTBXXX.AFS']; at = lambda i: struct.unpack_from('<I', old, 8 + 8 * i)[0]; done = {i for i, *_ in BROMIDES} | set(range(100, 168))
    for i in range(195):
        n, = struct.unpack_from('<I', old, 12 + 8 * i); a, b = old[at(i):at(i) + n], new[at(i):at(i) + n]
        if i not in done: assert a == b, i
        elif i > 167: _, _, x, y0, y1 = next(k for k in BROMIDES if k[0] == i); c = (og_adc.tex(a, 0xb0) != og_adc.tex(b, 0xb0)).any(2); c[y0:y1, x - 18:x + 18] = False; assert not c.any() and a[0x800d0:] == b[0x800d0:], i      # nothing but the name changes
    im = Image.new('RGB', (290 * 6, 360 * 3))
    for k, (i, *_) in enumerate(BROMIDES):
        for j, d in enumerate((old, new)): im.paste(Image.fromarray(og_adc.tex(d, at(i) + 0xb0)).convert('RGB').crop((0, 0, 280, 355)), ((k % 3 * 2 + j) * 290, k // 3 * 360))
    im.save(ROOT + '/work/ogs/album-bromides.png')
    for i in range(68):                                                       # pages as stored: old above new
        im = Image.new('RGB', (1024, 1028), (60, 60, 120))
        for j, d in enumerate((old, new)): t = at(100 + i) + 0x50; im.paste(Image.fromarray(og_adc.tex(d, t, np.frombuffer(d, '<u2', 16, t + 0x40020))).convert('RGB'), (0, 516 * j))
        im.save('%s/work/ogs/album-page%02d.png' % (ROOT, i))
    print('letter sizes', [script_page(p)[1] for p in pages()])


if __name__ == '__main__': check()
