"""Oogami: staff rolls (END, END2; texts in text/og/credits.tsv), movie player (XXMOV), logo of the play, disc label. pictures(read) -> {file name: bytes}.
CLI: og_art_credits.py -> check sheets work/ogs/credits-*.png"""
import collections, functools, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import og_adc as A
from sw1_gfx import B, K, R, S
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = 4       # supersampling


# --- letters ------------------------------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def mask(t, font, size, sw=0, sq=1.0):
    """one line of text -> (L image, row of the baseline in it)"""
    f = ImageFont.truetype(font, round(size * Q)); p = round((sw + 2) * Q); up, dn = round(size * 1.05) * Q + p, round(size * .35) * Q + p; w = f.getlength(t)
    m = Image.new('L', (int(w) + 2 * p + 2 * Q, up + dn)); ImageDraw.Draw(m).text((p, up), t, 255, font=f, anchor='ls', stroke_width=round(sw * Q))
    m = m.resize((max(1, round(m.width * sq / Q)), m.height // Q), Image.LANCZOS); return m, up // Q


def width(t, font, size, sw=0, sq=1.0): return (ImageFont.truetype(font, round(size * Q)).getlength(t) / Q + 2 * sw) * sq


def fitted(t, font, size, room, sw=0):
    """size and squeeze so that the line fits: narrower down to 80 %, then smaller"""
    while width(t, font, size, sw, .8) > room and size > 8: size -= .5
    return size, min(1, room / width(t, font, size, sw))


def line(t, font, size, fill, stroke=None, sw=0, room=999, glow=None, key=False):
    """(RGBA image, baseline). glow = colour of a soft light around; key = no half-transparent dots (edges fade into the dark)"""
    size, sq = fitted(t, font, size, room, sw); m, b = mask(t, font, size, 0, sq); im = Image.new('RGBA', m.size, (stroke or fill) + (0,))
    if sw:
        o, bo = mask(t, font, size, sw, sq); d = (o.width - m.width) // 2; im = Image.new('RGBA', o.size, stroke + (0,)); im.putalpha(o); c = Image.new('L', o.size); c.paste(m, (d, bo - b)); m, b = c, bo
        im = Image.composite(Image.new('RGBA', o.size, fill + (255,)), im, m); im.putalpha(ImageChops.lighter(o, m))
    elif key:
        v = np.minimum((np.asarray(m) / 255) ** (.65 if size < 24 else 1) * 1.1, 1); a = np.zeros(m.size[::-1] + (4,), 'u1'); a[..., :3] = v[..., None] * fill; a[..., 3] = np.where(v > (.42 if size < 24 else .22), 255, 0); return Image.fromarray(a), b
    else: im = Image.new('RGBA', m.size, fill + (0,)); im.putalpha(m)
    if key: im.putalpha(im.getchannel('A').point(lambda v: 255 if v > 110 else 0))
    return im, b


def over(im, L, x, y): im.alpha_composite(L, (max(0, round(x)), max(0, round(y))), (max(0, -round(x)), max(0, -round(y))))


class Sheet:
    """puts pictures into the quads of the frames of a Pair, one after the other"""
    def __init__(s, P, spare=()): s.P, s.used, s.spare = P, collections.defaultdict(set), spare       # spare = groups whose textures may be filled wherever no remaining quad lies

    def add(s, g, n, im, x, y, wide=999):
        """into the next free quads of frame n (n = list: the first frame with room)"""
        im = im.convert('RGBA'); c = im.getbbox(); im = im.crop(c); x += c[0]; y += c[1]; need = -(-im.width // wide)
        F = n if isinstance(n, list) else [n]
        for f in F: s.used[g, f]        # a frame that gets nothing is emptied
        for f in F:
            free = [i for i in range(len(s.P.G[g].frames[f])) if i not in s.used[g, f]]
            if len(free) >= need: s.P.text(g, f, im, round(x), round(y), keep=set(range(len(s.P.G[g].frames[f]))) - set(free[:need]), wide=wide); s.used[g, f] |= set(free[:need]); return
        raise ValueError('group %d frame %s is full' % (g, n))

    def done(s):
        for (g, n), u in s.used.items():
            if len(u) < len(s.P.G[g].frames[n]): s.P.text(g, n, Image.new('RGBA', (1, 1)), 0, 0, keep=u)
        fake = []
        for g in s.spare:       # an extra quad over the whole texture makes Pair count it as free; the bytes it overwrites are put back
            G = s.P.G[g]
            for t in range(G.ntex):
                at = G.at + G.q + 20 * len(G.quads); fake.append((at, bytes(s.P.a[at:at + 20]))); G.quads.append([0, 0, 0, 0, 0, 0, 256, 256, t, 0]); G.frames.append([len(G.quads) - 1]); s.P.new.append((g, len(G.frames) - 1, Image.new('RGBA', (1, 1)), 0, 0, set(), 0))
        a, b = s.P.done(); a = bytearray(a)
        for at, x in fake: a[at:at + 20] = x
        return bytes(a), b


def rolls():
    """credits.tsv -> [(file, frames, stack?, rows)]"""
    o = []
    for l in open(ROOT + '/text/og/credits.tsv', encoding='utf-8').read().split('\n'):
        if not l or l[0] == '#': continue
        if l[0] == '@': f, n, *k = l[1:].split(' '); o.append((f, [int(i) for i in n.split(',')], bool(k), []))
        else: o[-1][3].append((l.split('\t') + ['', ''])[:3])
    return o


# --- the play's logo ----------------------------------------------------------------------------------------------------------
WORDS = (('THE', (86, 26, 182, 90)), ('SCARLET', (70, 97, 306, 169)), ('LIZARD', (76, 178, 306, 250)))
LOGO = 312, 288       # size; its left edge is at x = -156 on the screen


def block(t, r):
    """heavy letters that fill the box r exactly -> L image of the logo's size, four times as large"""
    f = ImageFont.truetype(B, 400); w = [f.getbbox(c, stroke_width=14) for c in t]; top, end = min(b[1] for b in w), max(b[3] for b in w); m = Image.new('L', (sum(b[2] - b[0] + 26 for b in w) - 26, end - top)); x = 0
    for c, b in zip(t, w): ImageDraw.Draw(m).text((x - b[0], -top), c, 255, font=f, stroke_width=14); x += b[2] - b[0] + 26
    o = Image.new('L', (LOGO[0] * Q, LOGO[1] * Q)); o.paste(m.resize(((r[2] - r[0]) * Q, (r[3] - r[1]) * Q), Image.LANCZOS), (r[0] * Q, r[1] * Q)); return o


def logo(old):
    """old = the Japanese logo (176x288) -> (new logo, its shape as L image)"""
    a = np.asarray(old).astype(int); lz = (a[..., 3] > 0) & ((a[..., 0] > 243) | (a[..., :3].min(-1) > 60)); lz = np.asarray(Image.fromarray((lz * 255).astype('u1')).filter(ImageFilter.MedianFilter(3))) > 0 | (lz & (a[..., :3].min(-1) > 60))
    red, dark = (230, 0, 8), (24, 0, 0); im = Image.new('RGBA', LOGO); m = functools.reduce(ImageChops.lighter, (block(*w) for w in WORDS)); back = m.filter(ImageFilter.MaxFilter(9)); down = lambda i: i.resize(LOGO, Image.LANCZOS)
    im.alpha_composite(flat(down(back), dark)); im.alpha_composite(flat(down(m), red)); L = np.zeros(LOGO[::-1] + (4,), 'u1'); L[:, :176][lz] = np.asarray(old)[lz]; im.alpha_composite(Image.fromarray(L)); return im


def flat(m, c): o = Image.new('RGBA', m.size, c + (0,)); o.putalpha(m); return o


# --- staff rolls --------------------------------------------------------------------------------------------------------------
GREY = (189, 189, 189)


def put(P, s, g, n, t, font, size, x, y, al='l', fill=GREY, room=560):
    """a line with its baseline at y; x = left, middle or right end"""
    L, b = line(t, font, size, fill, room=room, key=True); s.add(g, n, L, x - {'l': 0, 'c': L.width / 2, 'r': L.width}[al], y - b)


def show(a, b):
    P = A.Pair(a, b); s = Sheet(P, (1,)); g = 1
    im, _ = line('Third Flower Division Special Show', S, 27, GREY, key=True); two = line('"The Scarlet Lizard"', S, 40, GREY, key=True)[0]; W = Image.new('RGBA', (max(im.width, two.width), 100)); W.paste(im, ((W.width - im.width) // 2, 0)); W.alpha_composite(two, ((W.width - two.width) // 2, 42)); s.add(g, 0, W, -W.width / 2, -52)
    for n, t in (6, 'Cast'), (28, 'Musicians'), (34, 'Staff'): put(P, s, g, n, t, S, 54, 0, 16, 'c')
    for f, n, stack, T in rolls():
        if f != 'END': continue
        if stack:
            H = [22 if not v else 64 + 26 for _, v, _ in T]; y = -sum(H) / 2 - 2
            for (r, v, _), h in zip(T, H):
                if v: put(P, s, g, n, r, S, 21, 0, y + 20, 'c'); put(P, s, g, n, v, S, 38, 0, y + 58, 'c')
                else: put(P, s, g, n, r, S, 21, 0, y + 6, 'c')
                y += h
            continue
        k = sum(bool(r) for r, _, _ in T) - 1; step = min(46, (372 - 8 * k) / len(T)); Z = min(32, step * .72); z = [19, Z, 17]; gap = 18, 10
        while True:
            w = [max(width(r[i] and ('(%s)' % r[i] if i == 2 else r[i]), S, z[i]) for r in T) for i in range(3)]
            if sum(w) + sum(gap) <= 564 or z[1] < 20: break
            z = [z[0] - .1, z[1] - .3, z[2] - .1]
        x = -(sum(w) + gap[0] + (gap[1] if w[2] else 0)) / 2 + w[0]; y = -(step * len(T) + 8 * k) / 2 + step * .74
        for i, (r, v, c) in enumerate(T):
            if r and i: y += 8
            if r: put(P, s, g, n, r, S, z[0], x, y, 'r')
            put(P, s, g, n, v, S, z[1], x + gap[0], y)
            if c: put(P, s, g, n, '(%s)' % c, S, z[2], x + gap[0] + width(v, S, z[1]) + gap[1], y)
            y += step
    new = logo(P.frame(0, 0)); paper(P.S[0], new); P.S[0][:LOGO[1], 640:640 + LOGO[0]] = np.asarray(new); a, b = s.done(); G = P.G[0]      # the logo goes into the empty side of the paper's texture
    a = bytearray(a); struct.pack_into('<8h', a, G.at + G.q + 20 * G.frames[0][0], *LOGO, 156, 142, 160, 0, 160 + LOGO[0] // 4, LOGO[1] // 2); return bytes(a), b


def paper(T, new):
    """the pressed logo in the paper: smooth paper from both sides, then the new shape"""
    r = 236, 92, 406, 392; x0, y0, x1, y1 = r; src = T.copy().astype(float); w = x1 - x0; h = y1 - y0; f = np.ones((h, w)); e = 12
    for i in range(e): f[i, :] = np.minimum(f[i, :], i / e); f[-1 - i, :] = np.minimum(f[-1 - i, :], i / e); f[:, i] = np.minimum(f[:, i], i / e); f[:, -1 - i] = np.minimum(f[:, -1 - i], i / e)
    up = np.clip((np.arange(h) - h / 2) / 24 + .5, 0, 1)[:, None, None]; p = src[y0:y1, x0 - w:x0] * (1 - up) + src[y0:y1, x1:x1 + w] * up; f = f[..., None]; src[y0:y1, x0:x1] = src[y0:y1, x0:x1] * (1 - f) + p * f
    m = Image.new('L', (640, 480)); m.paste(new.getchannel('A'), (320 - 156, 240 - 142)); m = np.asarray(m.filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255; d = np.zeros_like(m); d[2:, 2:] = m[2:, 2:] - m[:-2, :-2]
    a = src[:480, :640, :3]; a += m[..., None] * np.array((9, -14, -12)) + d[..., None] * np.array((16, 22, 22)); T[:480, :640, :3] = a.clip(0, 255)


def roll(a, b):
    P = A.Pair(a, b); s = Sheet(P, (1,)); W = (238, 238, 238)
    for n, T in [(n[0], T) for f, n, _, T in rolls() if f == 'END2']:
        F = P.G[1].frames[n]; rows = collections.defaultdict(list)
        for j, i in sorted(enumerate(F), key=lambda e: -P.G[1].quads[e[1]][3]):
            w, h, cx, cy = P.G[1].quads[i][:4]; cy = next((-y for y, r in rows.items() if y <= -cy < y + r[0][1]), cy)      # a dot between two words belongs to their line
            if n != 12 or h == 32 or -cy == -236: rows[-cy].append((j, h, -cx, -cx + w))
            else: s.used[1, n].add(j)
        assert len(rows) == len(T), (n, len(rows), len(T))
        for (y, q), (t, *_) in zip(sorted(rows.items()), T):
            x = (min(i[2] for i in q) + max(i[3] for i in q)) // 2; h = q[0][1]; put(P, s, 1, n, t, R, {16: 16, 24: 20, 32: 27}[h], x, y + {16: 13, 24: 19, 32: 26}[h], 'c', W, 620)
    s.used[1, 21] = {j for j, i in enumerate(P.G[1].frames[21]) if P.G[1].quads[i][1] != 64}; L, base = line('The End', S, 46, W, key=True); s.add(1, 21, L, 262 - L.width, 172 - base)
    return s.done()


# --- movie player --------------------------------------------------------------------------------------------------------------
WHITE, BLACK, RED, CREAM, INK, PLATE = (255, 255, 255), (0, 0, 0), (255, 0, 0), (255, 246, 238), (49, 49, 49), (197, 197, 197)
TELOP = ['Stage Show "The Scarlet Lizard"', "The Scarlet Lizard's Hideout", 'The Scarlet Lizard (Michie Tomizawa)', 'The Scarlet Lizard (Sumire Kanzaki)', 'Masae (Chisa Yokoyama)', 'Masae (Sakura Shinguji)', '', '',
         'Kojiro Akechi (Mayumi Tanaka)', 'Kojiro Akechi (Kanna Kirishima)', 'Masae!', 'Akechi!', 'Ah!!', 'A villain, I tell you!', 'Bang, bang!!', 'A gunshot!?', 'Ha ha ha ha!', "We've been waiting for this!!",
         'Kid Red (Yuriko Fuchizaki)', 'Kid Red (Kohran Li)', "I won't forgive you!!", 'Nailed it', 'Skull X (Urara Takano)', 'Skull X (Maria Tachibana)', 'Clang', 'Sparks fly', 'Clang, ka-clang', 'Blade crosses blade', 'Claaang...',
         'Neither gives an inch', 'Clash', 'And then the balance breaks...', 'Swish...!!', 'A split-second strike', 'Stab!!', 'A flash that rends the dark', '', 'Stop...', '', 'Stop this...', '', '']
MENU = [((119, 0, 119), '"Story Digest" Footage', ['Act 1,|Part 1', 'Act 1,|Part 2', 'Act 1,|Part 3', 'Act 1,|Part 4', 'Act 1,|Part 5', 'Act 2,|Part 1', 'Act 2,|Part 2', 'Act 2,|Part 3'], 12),
        ((0, 119, 119), '"The Scarlet Lizard" Stage Footage', ['Part One (Edited)', 'Part Two (Love Is Forever)'], 6),
        ((0, 119, 0), 'Rehearsal Footage', ['Sakura', 'Sumire', 'Maria', 'Kanna', 'Iris', 'Kohran', 'Orihime', 'Leni'], 12),
        ((119, 119, 0), 'Special Footage', ['To Arms! Imperial Combat Revue (Kai II)'], 5),
        ((119, 68, 0), 'Continuous Play', ['Stage Footage'], 5)]


def row(s, g, n, y, *parts, size=20, fill=WHITE, stroke=None, one=False, wide=999):
    """parts = (text, x, room, align) on the baseline y; one = all of them in one picture"""
    im = Image.new('RGBA', (700, 60)); on = []
    for t, x, room, al in parts:
        L, b = line(t, R, size, fill, stroke, 1.6 if stroke else 0, room, key=True); x -= {'l': 2, 'c': L.width / 2, 'r': L.width - 2}[al]
        if one: im.alpha_composite(L, (round(x) + 350, 40 - b))
        else: s.add(g, n, L, x, y - b, wide)
    if one: s.add(g, n, im, -350, y - 40, wide)


def telops(P, s, g):
    for n, t in enumerate(TELOP):
        if t: L, b = line(t, S if n == 0 else K, 25, WHITE, BLACK, 2, 255, key=True); s.add(g, n, L, -L.width / 2, 9 - b)


def glowing(t, w, h, c, size=23):
    """white letters with a coloured glow on black, as in the lists of films"""
    size, sq = fitted(t, K, size, w - 14); w = min(w, 2 * int(width(t, K, size, 0, sq) / 2) + 18); m, b = mask(t, K, size, 0, sq); M = Image.new('L', (w, h)); M.paste(m, ((w - m.width) // 2, h // 2 + 8 - b)); g = M.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.2)); g = np.minimum(np.asarray(g) / 255 * 1.2, 1)[..., None]
    v = np.asarray(M)[..., None] / 255; return Image.fromarray(np.dstack([(g * c * (1 - v) + 255 * v), np.full((h, w), 255)]).round().astype('u1'))


def movies(a, b):
    """films to choose from, their messages, captions"""
    P = A.Pair(a, b); P.first[8] = 7; s = Sheet(P, range(10))      # groups 7 and 8 name the same picture: one common picture for both
    for g, (c, title, items, new) in enumerate(MENU):
        x, y, x1, y1 = P.box(g, 0); im = P.frame(g, 0); im.paste(WHITE + (255,), (5, 5, im.width - 5, im.height - 5)); L, b = line(title, K, 26, c, room=im.width - 36); over(im, L, (im.width - L.width) / 2, 31 - b); s.add(g, 0, im, x, y, 254)
        for n, t in enumerate(items, 1):
            x, y, x1, y1 = P.box(g, n); w = x1 - x; parts = t.split('|')
            L = [glowing(p, max(w, 150) // len(parts), 36, c) for p in parts]; L = [i.crop((5 * (k > 0), 0, i.width - 5 * (k < len(L) - 1), 36)) for k, i in enumerate(L)]; x = (x + x1 - sum(i.width for i in L)) // 2
            for im in L: s.add(g, n, im, x, y); x += im.width
        x, y, x1, y1 = P.box(g, new); im = P.frame(g, new); D = ImageDraw.Draw(im); q = np.asarray(im).copy(); yy, xx = np.mgrid[:44, :44]; q[(xx - 21.5) ** 2 + (yy - 21.5) ** 2 < 14.6 ** 2] = c + (255,); im = Image.fromarray(q)
        L, b = line('NEW', B, 13, WHITE); over(im, L, 22 - L.width / 2, 26.5 - b); s.add(g, new, im, x, y)
    for n, y, t in (0, -164, 'The Edit Play movie file'), (1, -134, 'was not found. To load it, insert'), (2, -104, 'the memory card you were using'), (4, -44, 'once again.'), (5, -14, 'Press the Start Button to cancel loading'), (6, 16, 'and play the unedited footage.'): row(s, 5, n, y, (t, -173, 348, 'l'), wide=254)
    row(s, 5, 3, -74, ('in Port', -111, 63, 'r'), (', Socket', -86, 104, 'l'))
    for n, y, t in (0, -140, 'No Edit Play movie file was'), (1, -110, 'found on the memory card.'), (2, -80, 'Play the unedited footage'), (3, -50, 'instead?'): row(s, 6, n, y, (t, -145, 312, 'l'), wide=254)
    yes, no = ('Yes', -52, 60, 'c'), ('No', 39, 60, 'c'); row(s, 6, 4, 10, yes, ('/', -1, 20, 'c'), no, one=True); row(s, 6, 5, 10, yes, fill=RED); row(s, 6, 6, 10, no, fill=RED)
    for g, T in ((7, ['Press the Open Button', 'and open the disc door.', 'Please swap the discs.', 'After you have swapped', 0, 'please close', 'the disc door.']), (8, ['This is not', 0, 'of Ichiro Ogami.', 'Press the Open Button,', 'open the disc door', 'and swap the discs.', 0, 'then close the disc door.'])):
        for n, t in enumerate(T):
            if t: row(s, g, n, (-168 if g == 7 else -183) + 30 * n, (t, -157, 316, 'l'), size=19, wide=254)
    disc = 'Disc No.', -157, 82, 'l'
    row(s, 7, 4, -48, disc, ('and No.', 58, 102, 'r'), (',', 83, 20, 'l'), size=19); row(s, 8, 1, -153, disc, ('of The Struggles', -45, 200, 'l'), size=19); row(s, 8, 6, -3, ('Insert Disc', -157, 82, 'l'), (',', -47, 20, 'l'), size=19)
    telops(P, s, 9); a, b = s.done(); b = bytearray(b); t, u = P.T[7][0], P.T[8][0]; b[u:u + 16 + 32768] = b[t:t + 16 + 32768]; return a, bytes(b)


def bar(im, x0, x1):
    """lettering off a plate: a clean column of it over all others"""
    a = np.array(im); c = [x for x in range(x0, x1) if not ((a[:-5, x, :3].max(-1) < 110) & (a[:-5, x, 3] > 0)).any()]; x = min(c, key=lambda x: ((a[:, x, 3] > 0).sum(), (a[:, x, :3].min(-1) > 225).sum())); a[:, x0:x1] = a[:, x:x + 1]; a[:np.argmax(a[:, x, 3] > 0)] = 0; return Image.fromarray(a)


def editor(a, b):
    """edit play: messages, help, captions, the picture of the monitor"""
    P = A.Pair(a, b); s = Sheet(P, (1, 2, 3, 4)); telops(P, s, 1); st = dict(fill=(0, 0, 0), stroke=CREAM); red = dict(fill=RED, stroke=CREAM); yes, sl, no = ('Yes', -51, 60, 'c'), ('/', -1, 20, 'c'), ('No', 47, 60, 'c')
    P.S[0][:138, 288:488] = np.asarray(monitor(P.frame(0, 10)))
    for n, t in (0, 'No memory card was found.'), (17, 'No memory card was found.'), (18, 'This is the wrong save file.'):
        row(s, 2, n, -87, (t, 0, 480, 'c'), **red); row(s, 2, n, -38, ('To save, reinsert the memory card you were using', -241, 482, 'l'), **st)
        row(s, 2, n, -8, ('in Port', -180, 66, 'r'), (', Socket', -153, 108, 'l'), ('.', -21, 20, 'l'), **st); row(s, 2, n, 108, ('Press the Start Button to cancel saving.', 0, 480, 'c'), **st)
    for y, t in (-38, 'If you start the game as it is,'), (-8, 'your edited data cannot be saved.'), (22, 'To save it, this memory card needs'), (52, '36 free blocks.'): row(s, 2, 1, y, (t, -224, 440, 'l'), **st)
    row(s, 2, 1, -87, ('There is no free space on the memory card.', 0, 440, 'c'), **red); row(s, 2, 1, 108, ('Press the Start Button to cancel saving.', 0, 480, 'c'), **st)
    for n, x, T in (2, -187, ('Overwrite the movie file', 'with your edited data?')), (3, -231, ('Create a new movie file', 'to save your edited data?')), (4, 0, ('Continue without saving your edited data?',)):
        for i, t in enumerate(T): row(s, 2, n, -38 + 30 * i, (t, x, 480, 'l' if x else 'c'), **st)
    for n in 2, 3, 4, 19: row(s, 2, n, 54, yes, sl, no, one=True, **st)
    row(s, 2, 15, 54, yes, **red); row(s, 2, 16, 54, no, **red); row(s, 2, 19, -87, ('The file could not be saved.', 0, 440, 'c'), **red); row(s, 2, 19, -38, ('Cancel saving?', 0, 440, 'c'), **red)
    again, view, good = ('Edit Again', -168, 130, 'c'), ('View the Result', 10, 156, 'c'), ('All Done', 179, 110, 'c'); row(s, 2, 11, -38, ('Editing is finished.', 0, 440, 'c'), **st); row(s, 2, 11, 54, again, ('/', -86, 20, 'c'), view, ('/', 107, 20, 'c'), good, one=True, **st)
    for n, p in (12, again), (13, view), (14, good): row(s, 2, n, 54, p, **red)
    # help
    im = P.frame(3, 0); im.paste(PLATE + (255,), (46, 19, 546, 100))
    for t, z, x, y in ('"The Scarlet Lizard" Edit Play', 25, None, 40), ('Edit the stage show "The Scarlet Lizard" any way you', 20, 55, 67), ('like, and complete a work of your own.', 20, 55, 93): L, b = line(t, R, z, INK, room=486); over(im, L, (im.width - L.width) / 2 if x is None else x, y - b)
    s.add(3, 0, im, -296, -204, 508)
    for n, t in (4, 'What You Do'), (5, 'Controls'), (6, 'Start Edit Play'): im = bar(P.frame(3, n), 12, 174); L, b = line(t, R, 21, INK, WHITE, 1.8, 164); over(im, L, 93 - L.width / 2, 25 - b); s.add(3, n, im, *P.box(3, n)[:2])
    for n, t in (7, '1. Switch cameras to choose the footage to use'), (8, '2. Choose captions and insert them into the footage'), (9, 'D-Pad Left/Right'), (10, 'A Button'), (11, 'R Trigger'), (12, 'L Trigger'), (13, 'Start Button'):
        im = P.frame(3, n); im = bar(im, 8, im.width - 9); L, b = line(t, R, 20, WHITE, INK, 2, im.width - 22); over(im, L, (im.width - L.width) / 2, 21 - b); s.add(3, n, im, *P.box(3, n)[:2])
    pale = dict(size=15, fill=(164, 164, 164), stroke=PLATE); T = 'What You Do', 'Controls', 'Start Edit Play'
    for n, l, r in (14, 2, 1), (15, 0, 2), (16, 1, 0): row(s, 3, n, -48, (T[l], -168, 104, 'r'), **pale); row(s, 3, n, -48, (T[r], 172, 104, 'l'), **pale)
    st = dict(fill=INK, stroke=PLATE, size=19); red = dict(fill=RED, stroke=PLATE, size=19); row(s, 4, 0, 145, ('What appears on the main monitor (the large screen in the', -253, 508, 'l'), **st); row(s, 4, 0, 175, ('middle) remains as your edited footage.', -253, 508, 'l'), **st)
    for y, x, t in (-5, -61, 'Choose the caption to insert'), (38, -61, 'Insert the chosen caption'), (81, -122, 'Swap the main monitor and'), (111, -122, 'sub monitor R (small screen on the right)'), (154, -122, 'Swap the main monitor and'), (184, -122, 'sub monitor L (small screen on the left)'): row(s, 4, 1, y, (t, x, 394, 'l'), **st)
    row(s, 4, 2, -5, ('Edit Play will now begin.', 0, 400, 'c'), **st); row(s, 4, 2, 42, ('Are you ready?', 0, 300, 'c'), **red); row(s, 4, 2, 77, ('/', -14, 20, 'c'), **st)
    for y, t in (126, 'If you want to end Edit Play partway through,'), (156, 'press the Start Button. Everything after'), (186, 'that point will be left unedited.'): row(s, 4, 2, y, (t, -116, 394, 'l'), **st)
    for n, k in (3, st), (5, red): row(s, 4, n, 77, ('Yes', -52, 50, 'c'), **k); row(s, 4, n + 1, 77, ('No', 39, 60, 'c'), **k)
    return s.done()


def monitor(im):
    """red light with the outlines of the logo"""
    a = np.asarray(im)[..., :3].astype(float); yy, xx = np.mgrid[:138, :200]; r = np.hypot((xx - 100) / 78, (yy - 68) / 69); k = (r * 40).astype(int); o = np.zeros_like(a)
    for i in range(k.max() + 1):
        m = k == i
        if m.any(): o[m] = np.percentile(a[m], 40 if i < 40 else 50, 0)
    o = np.asarray(Image.fromarray(o.astype('u1')).filter(ImageFilter.GaussianBlur(2))).astype(float); o[r > 1.02] = a[r > 1.02]
    L = logo(Image.fromarray(np.asarray(A.Pair(*END).frame(0, 0)))); p = np.asarray(L).astype(int); e = (p[..., 3] > 60) & ((p[..., :3].max(-1) < 90) | (p[..., :3].min(-1) > 150)); dark = (p[..., 3] > 60) & ~e
    fit = lambda m: np.asarray(Image.fromarray((m * 255).astype('u1')).resize((141, 130), Image.LANCZOS)) / 255.; E, D = np.zeros((138, 200)), np.zeros((138, 200)); E[4:134, 30:171], D[4:134, 30:171] = fit(e), fit(dark); g = np.asarray(Image.fromarray((E * 255).astype('u1')).filter(ImageFilter.GaussianBlur(1.5))) / 255.
    o *= 1 - .45 * D[..., None]; o += np.minimum(E * 1.15 + g * .5, 1)[..., None] * (np.array((250, 170, 170)) - o) * .9; return Image.fromarray(o.clip(0, 255).astype('u1')).convert('RGBA')


END = None


def pictures(read):
    global END
    o = {}; END = read('END_A.BIN'), read('END_B.BIN')
    o['XXMOV_A.BIN'], o['XXMOV_B.BIN'] = movies(read('XXMOV_A.BIN'), read('XXMOV_B.BIN'))
    o['XXMOV_C.BIN'], o['XXMOV_D.BIN'] = editor(read('XXMOV_C.BIN'), read('XXMOV_D.BIN'))
    o['END_A.BIN'], o['END_B.BIN'] = show(read('END_A.BIN'), read('END_B.BIN'))
    o['END2_A.BIN'], o['END2_B.BIN'] = roll(read('END2_A.BIN'), read('END2_B.BIN'))
    return o


# --- check --------------------------------------------------------------------------------------------------------------------
def sheets(name, old, new, touched, bg=(70, 90, 70), pages=(), under=None):
    """before | after of the touched frames (pages = lists of frames shown together on one screen); every other frame must look as before"""
    P, N = A.Pair(*old), A.Pair(*new); L = []
    for g, G in enumerate(P.G):
        for n, F in enumerate(G.frames):
            if F and (g, n) not in touched and max(P.box(g, n)) < 400: assert P.box(g, n) == N.box(g, n) and P.frame(g, n).tobytes() == N.frame(g, n).tobytes(), (name, g, n)
    for F in pages:
        im = Image.new('RGB', (1284, 480), bg)
        for i, X in enumerate((P, N)):
            if under: im.paste(X.frame(*under), (i * 644, 0))
            for g, n in F: b = X.box(g, n); q = X.frame(g, n); im.paste(q, (b[0] + 320 + i * 644, b[1] + 240), q)
        L.append(im)
    for k in range(0, len(L), 6):
        s = Image.new('RGB', (1284 * 2 + 8, 484 * 3))
        for i, im in enumerate(L[k:k + 6]): s.paste(im, (i % 2 * 1292, i // 2 * 484))
        s.resize((s.width * 3 // 5, s.height * 3 // 5), Image.LANCZOS).save('%s/work/ogs/credits-%s-%d.png' % (ROOT, name, k // 6))


if __name__ == '__main__':
    os.makedirs(ROOT + '/work/ogs', exist_ok=True); read = lambda n: open(ROOT + '/work/og1/' + n, 'rb').read(); O = pictures(read)
    for n in O: assert len(O[n]) == len(read(n)), n
    E = [n for f, n, _, _ in rolls() if f == 'END']; two = lambda a, b: ((read(a), read(b)), (O[a], O[b]))
    sheets('end', *two('END_A.BIN', 'END_B.BIN'), {(1, n) for F in E for n in F} | {(1, n) for n in (0, 6, 28, 34)} | {(0, 0), (0, 1)}, pages=[[(0, 0)], [], [(1, 0)], [(1, 6)], [(1, 28)], [(1, 34)]] + [[(1, n) for n in F] for F in E], under=(0, 1))
    sheets('end2', *two('END2_A.BIN', 'END2_B.BIN'), {(1, n) for n in range(22)}, pages=[[(1, n)] for n in range(22)], under=(0, 0))
    sheets('films', *two('XXMOV_A.BIN', 'XXMOV_B.BIN'), {(g, n) for g in range(10) for n in range(42)} - {(0, 9), (0, 10), (0, 11)}, bg=(0, 0, 0), pages=[[(g, n) for n in range(len(MENU[g][2]) + 1)] for g in range(5)] + [[(5, n) for n in range(7)], [(6, n) for n in range(5)], [(6, 5), (6, 6)], [(7, n) for n in range(7)], [(8, n) for n in range(8)], [(0, 12)], [(1, 6)]])
    sheets('edit', *two('XXMOV_C.BIN', 'XXMOV_D.BIN'), {(g, n) for g in range(1, 5) for n in range(42)} - {(3, 1), (3, 2), (3, 3), (3, 17), (3, 18)} | {(0, 10)}, pages=[[(2, n)] for n in (0, 1, 2, 3, 4, 11, 17, 18, 19)] + [[(2, 12), (2, 13), (2, 14)], [(2, 15), (2, 16)], [(3, n) for n in (0, 1, 2, 3, 4, 7, 8, 16)] + [(4, 0)], [(3, n) for n in (0, 1, 2, 3, 5, 9, 10, 11, 12, 15)] + [(4, 1)], [(3, n) for n in (0, 1, 2, 3, 6, 13, 14)] + [(4, 2), (4, 3), (4, 6)], [(0, 10)]])
    for name, g, f in ('films', 9, 'XXMOV_A.BIN XXMOV_B.BIN'), ('edit', 1, 'XXMOV_C.BIN XXMOV_D.BIN'):
        im = Image.new('RGB', (1240, 42 * 21), (70, 90, 70)); f = f.split(' ')
        for i, X in enumerate((A.Pair(*map(read, f)), A.Pair(*(O[x] for x in f)))):
            for n in range(42): q = X.frame(g, n); im.paste(q, (n % 2 * 620 + i * 310, n // 2 * 42), q)
        im.save('%s/work/ogs/credits-%s-captions.png' % (ROOT, name))
