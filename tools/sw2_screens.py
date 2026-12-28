"""Full screens of Sakura 2 with lettering: chapter title cards, loading screens, card game rules. patch(file name, bytes) -> bytes.
CLI: sw2_screens.py -> work/bg/screens.png, English screens"""
import functools, glob, os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c, sw1_gfx as G, sw2_bg as B
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# file, member: letter colour (or top and bottom), glow, English, where the Japanese starts
FLOWER = ROOT + '/tools/data/flower.png'
PK, W = (240, 92, 184), (255, 255, 255)
TITLES = {
    ('WPALL1', 0x71d800): (PK, W, 'Episode 1\nCapital in Bloom'),
    ('WPALL1', 0x760800): ((214, 190, 50), W, "Episode 2\nIris's Letter"),
    ('WPALL1', 0x78c000): ([(110, 50, 120), (170, 30, 70)], W, 'Episode 3\nOh! A Marriage Meeting'),
    ('WPALL1', 0x7c8800): ((0, 140, 10), W, 'Episode 4\nGo Wild!\nGreat Balls of Geisha', 80),
    ('WPALL1', 0x808800): ([(140, 125, 160), (90, 78, 110)], W, 'Episode 5\nHappy, Bashful\nSummer Vacation', 80),
    ('WPALL2', 0x79c000): ((16, 72, 160), W, 'Episode 6\nLeni,\nTake Up Your Gun'),
    ('WPALL2', 0x7d1800): ((172, 18, 140), W, 'Episode 7\nStar Festival\nOut of Season'),
    ('WPALL2', 0x814000): ((0, 0, 0), (225, 205, 215), 'Episode 8\nThe Longest Day\nin the Capital!?'),
    ('WPALL2', 0x826000): (W, (30, 170, 230), 'Episode 9\nMerry Christmas\nat the Theater', 80),
    ('WPALL2', 0x86f800): ([(215, 230, 240), (110, 140, 160)], (50, 70, 90), 'Episode 10\nLike Snow Falling\non the Streets', 80),
    ('WPALL3', 0x684800): ([(70, 0, 0), (225, 20, 20)], W, 'Episode 11\nGreatest Operation\non Earth'),
    ('WPALL3', 0x6a8800): ('rainbow', W, 'Final Episode\nElegy of the Maidens'),
    ('WPALL3', 0x904800): ((250, 130, 200), W, 'Episode 13\nFor You,\nthe Whistle Blows', 80),
}
RAIN = [(240, 150, 210), (110, 50, 150), (190, 30, 50), (235, 200, 40), (20, 140, 50), (30, 80, 180), (200, 170, 235)]
# N_LOAD.ALL: tiles of the middle strip (columns 8-11 of the screen), first tile of rows 0-13; the left tile of rows 7 and 8 is shared
STRIP = {0: (8, 28, 48, 68, 88, 107, 127, 147, 166, 177, 190, 210, 230, 250), 0x22000: (8, 28, 48, 68, 88, 108, 128, 148, 166, 177, 189, 209, 229, 249),
         0x42000: (8, 28, 48, 68, 88, 108, 128, 148, 166, 176, 188, 207, 227, 247)}


def spread(m, n): return np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * n + 1))) > 0
def box(z, r):
    """mean over (2r+1)^2, zeros outside"""
    for ax in (0, 1):
        z = np.moveaxis(z, ax, 0); c = np.cumsum(np.concatenate([np.zeros((r + 1,) + z.shape[1:]), z, np.zeros((r,) + z.shape[1:])]), 0)
        z = np.moveaxis((c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1), 0, ax)
    return z


def shrink(m, n): return ~spread(~m, n)


@functools.lru_cache(None)
def petals():
    """221 x 221 mask of the cherry blossom on every title card (tools/data/flower.png, gathered from the uncovered parts of the eight pink ones)"""
    a = np.array(Image.open(FLOWER))[..., 3] > 0; return a


def centre(a):
    """of the blossom: where its outline fits the picture's edges best"""
    P = petals(); g = a.sum(-1).astype(float); e = np.minimum(np.abs(np.diff(g, axis=0, prepend=0)) + np.abs(np.diff(g, axis=1, prepend=0)), 200)
    ring = P & ~shrink(P, 1); ring[:, :110] = 0; y, x = np.nonzero(ring); y -= 110; x -= 110
    return max((e[y + cy, x + cx].mean(), cy, cx) for cy in range(180, 300) for cx in range(480, 530))[1:]


def flower(a):
    """(petals, their shadow) on this card"""
    P = petals(); cy, cx = centre(a); M = np.zeros(a.shape[:2], bool); M[cy - 110:cy + 111, cx - 110:cx + 111] = P[:, :640 - cx + 110]
    S = np.zeros_like(M); S[7:, 5:] = M[:-7, :-5]; return M, S & ~M


def clean(a, y0, ink, pink):
    """card without its lettering: the blurred scene, the petals and their shadow are each filled from their own pixels"""
    g = a.sum(-1) / 3; im = Image.fromarray(g.astype(np.uint8)); rng = np.array(im.filter(ImageFilter.MaxFilter(3))).astype(int) - np.array(im.filter(ImageFilter.MinFilter(3)))
    P, S = flower(a); edge = spread(P, 2) & ~shrink(P, 2); m = rng > 38; m[:y0] = 0; m[345:] = 0; m[:, :25] = 0; m[:, 634:] = 0; m &= ~edge
    m = shrink(spread(m, 9), 6); cy, cx = centre(a); yy, xx = np.mgrid[:480, :640]; rows = m[:, 60:].any(1)[:, None]
    m |= edge & rows & (xx < cx + 40) | (np.hypot(yy - cy, xx - cx) < 34) & ~P
    hit = G.near(*ink, d=110)(a.astype(int)); hit[:y0] = 0; hit[345:] = 0; m |= spread(hit & spread(m, 14) & edge, 3); out = a.astype(float)
    for cls in (~P & ~S, P, S):
        need = m & cls | (edge & m & cls); src = np.where((cls & ~m)[..., None], a, 0); k = (cls & ~m).astype(float)
        f = src.astype(float); acc, wt = f * 0, k * 0          # normalised blur, growing until every hole is reached
        fill = np.full(a.shape, np.nan)
        for r in (3, 6, 12, 25, 50, 100):
            bl = lambda z: box(box(z, r), r)
            w = bl(k); ok = need & np.isnan(fill[..., 0]) & (w > (.04 if r < 50 else 1e-4))
            if ok.any():
                for c in range(3): fill[..., c][ok] = (bl(f[..., c])[ok] / w[ok])
        hole = need & ~np.isnan(fill[..., 0]); out[hole] = fill[hole]; k = (cls & ~need | hole).astype(float)[..., None]      # then smooth the steps between radii
        for _ in range(3): out[hole] = (box(out * k, 5) / np.maximum(box(k, 5), 1e-6))[hole]
    if pink:
        cy, cx = centre(a); C = np.array(Image.open(FLOWER).convert('RGB')); y, x = np.nonzero(petals()); out[cy - 110 + y, cx - 110 + x] = C[y, x]
    return out.round().clip(0, 255).astype(np.uint8), m


def title(a, fill, glow, txt, y0=130):
    ink = RAIN if fill == 'rainbow' else fill if isinstance(fill, list) else [fill]; c, m = clean(a, y0, ink, not re.match('Episode (7|8|9|10)\\b|Final', txt)); im = Image.fromarray(c); L = txt.split('\n'); y, x = np.nonzero(m); Q = 4
    size = next(z for z in range(62, 20, -1) if all(G.ImageFont.truetype(G.S, z).getlength(l) + 40 + 26 * k <= 590 for k, l in enumerate(L)))
    f = G.ImageFont.truetype(G.S, size * Q); step = size * 1.08; top = (int(y.min()) + int(y.max())) / 2 - step * (len(L) - 1) / 2 + size * .35
    t, o = Image.new('L', (640 * Q, 480 * Q)), Image.new('L', (640 * Q, 480 * Q))
    for k, l in enumerate(L):
        p = ((40 + 26 * k) * Q, (top + k * step) * Q); ImageDraw.Draw(t).text(p, l, 255, font=f, anchor='ls'); ImageDraw.Draw(o).text(p, l, 255, font=f, anchor='ls', stroke_width=3 * Q)
    t, o = (i.resize((640, 480), Image.LANCZOS) for i in (t, o)); sh = Image.new('L', (640, 480)); sh.paste(o, (4, 5)); sh = sh.filter(ImageFilter.GaussianBlur(2)).point(lambda v: v * 5 // 10)
    im.paste((40, 34, 44), (0, 0), sh); im.paste(glow, (0, 0), o.filter(ImageFilter.GaussianBlur(1)))
    col = Image.new('RGB', (640, 480), W); d = ImageDraw.Draw(col)
    if fill == 'rainbow':
        for x in range(640):
            u = min(max((x - 40) / 560, 0), .999) * (len(RAIN) - 1); i = int(u); d.line((x, 0, x, 480), tuple(int(p + (q - p) * (u - i)) for p, q in zip(RAIN[i], RAIN[i + 1])))
    elif isinstance(fill, list):
        for k in range(len(L)):
            y0 = top + k * step - size * .72
            for j in range(int(step) + 1): d.line((0, y0 + j, 640, y0 + j), tuple(int(p + (q - p) * min(1, j / (size * .75))) for p, q in zip(*fill)))
    else:
        col.paste(fill, (0, 0, 640, 480))
    im.paste(col, (0, 0), t); return np.array(im)


def to555(c, old):
    """colours back to 15 bits; the top bit and every untouched pixel stay"""
    new = c.astype(int) * 31 + 127; new = new // 255; v = (new[..., 0] << 10 | new[..., 1] << 5 | new[..., 2]) | old & 0x8000
    return np.where((c == B.rgb1555(old)).all(-1), old, v).astype('<u2')


def card(raw, spec):
    t = B.tiles(raw).copy(); s = B.screen(t[1:]); h = len(s); new = to555(title(B.rgb1555(s[:480]), *spec), s[:480]); s = np.concatenate([new, s[480:]]); t[1:1 + h // 32 * 20] = B.cells(s); return B.untile(t)


def loading(a, x, y):
    """'Now Loading' in the black strip, above row 224 (N_LOAD uses the next tile twice) whose inside starts at x, y (100 x 404)"""
    im = Image.fromarray(a); im.paste((0, 0, 0), (x, y, x + 100, y + 404)); im = im.convert('RGBA')
    G.text(im, (x + 4, y + 90, x + 96, y + 190), 'Now\nLoading', W, None, 0, G.K, maxs=60, hard=False); return np.array(im.convert('RGB'))


def n_load(raw, first):
    t = B.tiles(raw).copy(); grid = [[(n if k or r != 8 else first[7]) + k for k in range(4)] for r, n in enumerate(first)]
    s = t[np.array(grid)].transpose(0, 2, 1, 3).reshape(448, 128); new = to555(loading(B.rgb1555(s), 270 - 256, 24), s).reshape(14, 32, 4, 32).transpose(0, 2, 1, 3)
    assert (new[7, 0] == new[8, 0]).all(), 'shared tile'; t[np.array(grid)] = new; return B.untile(t)


def battle(d):
    """battle loading screens: the big strip in the middle, or thin letters over a gold bar anywhere"""
    s, P = B.pvr(d); a = B.rgb565(s); y, x = np.mgrid[24:424, 270:370]; big = a[150:300, 262:264].max(-1).min() > 100
    if big:
        new = loading(a, 270, 24)
    else:
        m = _thin(); py, px = np.nonzero(m); k = np.arange(0, len(py), 7); g = a.min(-1); H, V = 480 - m.shape[0], 640 - m.shape[1]
        ok = np.ones((H, V), bool)
        for i in k: ok &= g[py[i]:py[i] + H, px[i]:px[i] + V] > 150
        y, x = np.nonzero(ok); assert len(y) == 1, 'loading strip not found'; y, x = int(y[0]) - 6, int(x[0]) - 1; new = a.copy(); r = new[y:y + 336, x:x + 36]
        bar = a[y:y + 336:2, x + 6:x + 26].min(1); new[max(0, y - 16):y + 352, x:x + 36] = 0; im = Image.fromarray(new); cx, cy = x + 16, y + 168        # the bar lies down, half as long
        im.paste(Image.fromarray(np.repeat(bar[None], 20, 0)), (cx - 84, cy - 10))
        t = Image.new('L', (168, 40)); ImageDraw.Draw(t).text((84, 27), 'Now Loading', 255, font=G.ImageFont.truetype(G.K, 34), anchor='ms')
        im.paste((230, 214, 197), (cx - 84, cy - 20), t); new = np.array(im)
    c = new.astype(int); v = (c[..., 0] * 31 + 127) // 255 << 11 | (c[..., 1] * 63 + 127) // 255 << 5 | (c[..., 2] * 31 + 127) // 255
    return B.unpvr(d, np.where((new == a).all(-1), s, v), P)


@functools.lru_cache(None)
def _thin():
    import sw2_tab as T
    return B.rgb565(B.pvr(T.load('LOAD00_1.CMP'))[0])[33:345, 465:498].min(-1) > 170


def rules(raw):
    """Millionaire rules over a dimmed drawing; the stars and the crossed-out cards stay"""
    s = B.screen(B.tiles(raw)); a = B.rgb1555(s); im = Image.fromarray(a).convert('RGBA'); g = a.astype(int); y, x = np.mgrid[:len(s), :640]
    lit = (g[..., 0] > 165) & (g[..., 2] > 150) & (g[..., 0] + 6 > g[..., 1]) & (y > 14) & (y < 424) & ((x > 37) | (x > 20) & (y < 75)) & ~((x > 495) & (y > 340) & (y < 392))
    m = spread(lit, 5); G.inpaint(im, (0, 0, 640, 448), lambda p: m[:len(p)] if p.shape[1] == 640 else None, 0)
    P = [(250, 235, 240), (250, 170, 215)]; f = G.C
    def put(r, t, z, al='l', font=f): G.text(im, r, t, P, (0, 0, 0), 2.5, font, al, z, hard=False)
    put((34, 22, 420, 72), 'Flower Division Rules', 40, font=G.S)
    for yy, t in ((97, 'First to 16 points wins.'), (227, 'Revolution: play four of a kind'), (257, 'and 2 becomes the weakest card!'), (299, 'Downfall: lose as the Millionaire'),
                  (329, 'and you drop straight to Beggar!!'), (367, 'For some reason, runs are not allowed.'), (403, 'Going out on a 2 or a joker is not allowed either.')):
        put((38, yy - 17, 494 if yy < 390 else 612, yy + 17), t, 27)
    for yy, t, n in ((97, 'Millionaire', '+4'), (128, 'Rich', '+2'), (157, 'Poor', '+1'), (187, 'Beggar', '0')): put((390, yy - 16, 520, yy + 16), t, 27, 'r'); put((524, yy - 16, 604, yy + 16), n + ' pts', 27, 'r')
    return B.untile(np.concatenate([B.cells(to555(np.array(im.convert('RGB')), s)), B.tiles(raw)[len(s) // 32 * 20:]]))


def member(name, o, raw):
    if name == 'CARD_HI': return rules(raw)
    if (name, o) in TITLES: return card(raw, TITLES[name, o])
    if name == 'N_LOAD': return n_load(raw, STRIP[o])


def names(): return {m for m, o in TITLES} | {'N_LOAD', 'CARD_HI'}


def patch(f, d):
    """(a disc file with its screens in English, {old table entry: new one}) or None when it has none"""
    n = os.path.basename(f).split('.')[0]
    if re.fullmatch(r'LOAD(DK)?\d.*', n): return s8c.pack(battle(s8c.unpack(d)), d), {}
    offs = [o for m, o in TITLES if m == n] + (list(STRIP) if n == 'N_LOAD' else [0x17e000] if n == 'CARD_HI' else [])
    if offs: return archive(d, {o: member(n, o, s8c.unpack(d[o:])) for o in offs})


def archive(d, new):
    """.ALL file with members replaced ({offset: unpacked bytes}), too big ones at its end; the programs list every member as (sector, packed length)"""
    out, T = bytearray(d), {}
    for o, u in new.items():
        n = s8c.unpack(d[o:], True)[1]; p = s8c.pack(u, d[o:o + 64]); at = o
        if len(p) > -(-n // 2048) * 2048: out += b'\0' * (-len(out) % 2048); at = len(out); out += p
        else: out[o:o + max(n, len(p))] = p.ljust(n, b'\0')
        assert s8c.unpack(bytes(out[at:])) == u
        if at != o or len(p) > n: T[struct.pack('<2I', o >> 11, n)] = struct.pack('<2I', at >> 11, len(p))
    return bytes(out), T


if __name__ == '__main__':
    import sw2_tab as T
    only = sys.argv[1:]; L = [(n, o, s) for (n, o), s in TITLES.items() if not only or '%x' % o in only]; im = Image.new('RGB', (1920, 460 * -(-len(L) // 3)))
    for i, (n, o, s) in enumerate(L):
        d = card(T.load('%s.ALL@%x' % (n, o)), s); im.paste(Image.fromarray(B.rgb1555(B.screen(B.tiles(d)[1:]))[:460]), (i % 3 * 640, i // 3 * 460))
    im.save('work/bg/screens.png')
    L = sorted({os.path.basename(f): f for f in glob.glob('work/s2d?/SAKURA2/LOAD*.CMP')}.items()); im = Image.new('RGB', (1920, 250 * 6))
    for i, (n, f) in enumerate(L):
        im.paste(Image.fromarray(B.rgb565(B.pvr(battle(T.load(n)))[0])[:480]).resize((316, 237)), (i % 6 * 320, i // 6 * 250))
    for i, o in enumerate(STRIP):
        t = B.tiles(n_load(T.load('N_LOAD.ALL@%x' % o), STRIP[o])); s = np.concatenate([np.concatenate([t[(n if k or r != 8 else STRIP[o][7]) + k] for k in range(4)], 1) for r, n in enumerate(STRIP[o])]); im.paste(Image.fromarray(B.rgb1555(s)).resize((64, 224)), (1300 + i * 70, 1250))
    im.save('work/bg/load.png'); Image.fromarray(B.rgb1555(B.screen(B.tiles(rules(T.load('CARD_HI.ALL@17e000')))))).save('work/bg/rules.png')
