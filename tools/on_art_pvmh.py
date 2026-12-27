"""Sakura Wars Online: pictures of the PVM files H to N and of NET_MAP2.BIN. pictures(read) -> {file name: new bytes}; net_map2_pictures(data) and exe_pictures(data) for the two programs, whose texts another tool changes.
Most rectangles come from the .CSB window files (NJTL texture names, NJSP quads of 64 bytes: texture, x, y, w, h .. u0 v0 u1 v1). CLI: check sheets work/ons/pvmh-*.png (Japanese left, English right)
Left alone: HIROMA.PVM (no window file and no program names it: a leftover of Guruguru Onsen 1), tiles in MAHJONG_M, signs drawn into the map buildings (NET_MAP_OBJ)."""
import os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import on_pics
from sw3_gfx import B, C, K, R, ROOT, S
Z = 4
BROWN = (84, 20, 0)


# --- drawing ----------------------------------------------------------------------------------------------------------------------
def wide(t, font, size): return ImageFont.truetype(font, 100).getlength(t) * size / 100


def fit(L, w, font, size, least):
    """size and squeeze: up to a quarter narrower first, then smaller"""
    for z in range(size, 5, -1):
        m = max(wide(t, font, z) for t in L)
        if m * least <= w: return z, min(1, w / m)


def put(a, r, t, font=B, size=20, ink=BROWN, rims=(), align='c', cy=None, lead=None, least=.78, drop=None, fill=None):
    """t into the rectangle r of the array a. rims = ((width, colour), ..) from the outside in; drop = (dx, dy, colour) shadow; fill(mask box) -> RGB picture instead of the plain ink"""
    x0, y0, x1, y1 = r; w, h = x1 - x0, y1 - y0; rim = max([k for k, _ in rims] + [0]); L = t.split('\n'); z, q = fit(L, w - 2 * rim - 1, font, size, least); f = ImageFont.truetype(font, z * Z); cap = -f.getbbox('H', anchor='ls')[1] / Z; lead = lead or z
    top = (h / 2 if cy is None else cy - y0) - (cap + lead * (len(L) - 1)) / 2; W = round(w / q * Z)
    if any(c in 'gjpqyQ,' for c in L[-1]): top = max(rim, min(top, h - rim - .24 * z - cap - lead * (len(L) - 1)))          # tails stay inside
    def mask(k):
        m = Image.new('L', (W, h * Z)); d = ImageDraw.Draw(m); full = 0
        for i, l in enumerate(L): x = W / 2 if align == 'c' else rim * Z / q + Z if align == 'l' else W - rim * Z / q; d.text((x, (top + cap + lead * i) * Z), l, 255, font=f, anchor={'c': 'ms', 'l': 'ls', 'r': 'rs'}[align], stroke_width=round(k * Z))
        n = np.asarray(m.resize((w, h), Image.BOX)).astype(float) / 255
        b = m.getbbox()
        if b and (b[0] <= 0 or b[1] <= 0 or b[2] >= W or b[3] >= h * Z): print('cut', t, r, b, (W, h * Z))
        return n
    p = a[y0:y1, x0:x1].astype(float); al = p[..., 3:] / 255; rgb = p[..., :3] * al
    def over(m, c):
        nonlocal al, rgb
        m = m[..., None]; rgb = np.asarray(c, float) * m + rgb * (1 - m); al = m + al * (1 - m)
    if drop: over(np.roll(mask(rim), (drop[1], drop[0]), (0, 1)), drop[2])
    for k, c in rims: over(mask(k), c)
    m = mask(0); over(m, fill(m) if fill else ink)
    a[y0:y1, x0:x1] = np.dstack([np.where(al > 0, rgb / np.maximum(al, 1e-6), 0), al * 255]).round().clip(0, 255)
    if z < 11 and font != C: print('small', z, t)


def grow(m, n=1):
    for _ in range(n): p = np.pad(m, 1); m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def heal(p, m, across=1., turns=600):
    """the dots m of p (view of an array) get colours that flow in from their surroundings; across > 1: more from the sides"""
    if not m.any(): return
    c = p[..., :3].astype(float); c[m] = c[~m].mean(0) if (~m).any() else 0
    for k in range(turns):
        q = np.pad(c, ((1, 1), (1, 1), (0, 0)), 'edge'); n = (across * (q[1:-1, :-2] + q[1:-1, 2:]) + q[:-2, 1:-1] + q[2:, 1:-1]) / (2 * across + 2); c[m] = n[m]
    p[..., :3] = c.round()


def light(p): return p[..., :3].astype(int) @ (3, 6, 1) // 10


def box(p):
    """rows [from, to) of the ink on clear ground"""
    y = np.flatnonzero((p[..., 3] > 100).any(1)); return y[0], y[-1] + 1


def word(a, r, t, **k):
    """lettering on clear ground: same place and colour"""
    p = a[r[1]:r[3], r[0]:r[2]]; y = box(p); q = p[p[..., 3] > 200]; u, n = np.unique(q[:, :3], axis=0, return_counts=True); k.setdefault('ink', tuple(int(v) for v in u[n.argmax()])); k.setdefault('cy', r[1] + sum(y) / 2); p[:] = 0; put(a, r, t, **k)


# --- mahjong ----------------------------------------------------------------------------------------------------------------------
def crystal(a, r, t, size, seed, least=.7):
    """the big calls: colours of the rows, splinters of light and the bright upper left edge of the original"""
    x0, y0, x1, y1 = r; p = a[y0:y1, x0:x1]; h, w = p.shape[:2]; solid = p[..., 3] > 200; L = light(p); dark = tuple(int(v) for v in np.median(p[solid & (L < 45)][:, :3], 0)); hit = solid & (L >= 60); ys = np.flatnonzero(hit.sum(1) > 3); y, Y = ys[0], ys[-1]; rows = np.zeros((h, 3))
    inner = ~grow(~hit, 2)
    for i in range(y, Y + 1):
        c = p[i][inner[i]][:, :3].astype(float); s = c.max(1) - c.min(1) if len(c) else c
        rows[i] = np.median(c[s >= np.median(s)], 0) if len(c) > 3 else np.nan
    ok = np.flatnonzero(~np.isnan(rows[:, 0]) & (rows.sum(1) > 0))
    for j in range(3): rows[:, j] = np.interp(np.arange(h), ok, rows[ok, j])
    edge = hit & ~np.roll(hit, (2, 2), (0, 1)); c = p[edge][:, :3].astype(float); s = c.max(1) - c.min(1); rim = np.median(c[s > np.percentile(s, 60)], 0)
    p[:] = 0
    def fill(m):
        n = np.flatnonzero((m > .5).any(1)); v = np.interp(np.arange(h), (n[0], n[-1]), (y, Y)).round().astype(int); g = np.repeat(rows[v][:, None], w, 1); q = random.Random(seed); T = Image.new('L', (w * 2, h * 2)); D = ImageDraw.Draw(T)
        for _ in range(w * h // 420): X, V = q.randrange(w * 2), q.randrange(h * 2); D.polygon([(X + q.randrange(-19, 20), V + q.randrange(-17, 18)) for _ in range(3)], q.randrange(110, 235))
        T = np.asarray(T.resize((w, h), Image.BOX))[..., None] / 255; g = g * (1 - T) + np.array((255, 238, 190)) * T; on = m > .5; e = on & ~np.roll(on, (2, 2), (0, 1)); g[e] = rim; return g
    put(a, r, t, font=B, size=size, rims=((4, dark),), fill=fill, least=least)


HANDS = {12: ('Four Kans', 'Big Wheels', 'All Green', 'All Honors', 'Four Concealed Triplets', 'Four Concealed, Single Wait', 'Nine Gates', 'Pure Nine Gates'),
         14: ('Big Three Dragons', 'All Terminals', 'Little Four Winds', 'Big Four Winds', 'Blessing of Heaven', 'Blessing of Earth', 'Thirteen Orphans', 'Pure Thirteen Orphans')}
SMALL = {12: [(288, 34 * i, t) for i, t in enumerate(('Nagashi Mangan', 'Dora', 'Four Riichi', 'Nine Terminals', 'Four-Kan Draw', 'Four Winds Draw'))] + [(288, 290, 'Robbing a Kan')],
         14: [(x, 34 * i, t) for x, L in ((288, ('Tsumo', 'East', 'South', 'West', 'North', 'Double East', 'Double South', 'White Dragon', 'Green Dragon', 'Red Dragon', 'Riichi', 'Pinfu', 'Tanyao', 'Iipeikou')),
                                          (382, ('Last Discard', 'Last Draw', 'Full Straight', 'Chanta', 'Three-Color Run', 'Three-Color Triplets', 'Seven Pairs', 'All Triplets', '3 Concealed Triplets', 'Three Kans', 'Little 3 Dragons', 'Terminals & Honors', 'Double Riichi', 'Half Flush'))) for i, t in enumerate(L)]
             + [(6 + 94 * i, 476, t) for i, t in enumerate(('Junchan', 'Full Flush', 'Ippatsu', 'Win on a Kan', 'Ryanpeikou'))]}
VALUE = ('Yakuman', 'Double Yakuman', 'Triple Yakuman', '4x Yakuman', '5x Yakuman', '6x Yakuman', '7x Yakuman', 'Mangan', 'Haneman', 'Baiman', 'Sanbaiman', 'Counted Yakuman', 'Wareme x2')


def strip(p, x):
    """rows of one colour each (dithered in twos): the free dots x stand for the whole row"""
    for j in 0, 1: c = np.median(p[:, x][:, j::2], 1, keepdims=True); p[:, j::2] = c


def hands(P):
    old = {n: P['#%d' % n].copy() for n in (12, 14)}
    ink = {n: grow((light(o) < 105) | (o[..., 0].astype(int) - o[..., 2] > 130), 2) for n, o in old.items()}
    for n in 12, 14:
        a = P['#%d' % n]; twin = 26 - n
        for i, t in enumerate(HANDS[n]):
            y = 58 * i; p = a[y:y + 58, 3:285]; m = ink[n][y:y + 58, 3:285]; o = old[twin][y:y + 58, 3:285]; free = ~ink[twin][y:y + 58, 3:285]; strip(p[:15, 6:276], np.s_[:24]); strip(p[51:56, 3:277], np.s_[:4])
            b = np.s_[17:51, 4:278]; q, k = p[b], m[b].copy(); see = k & free[b]; q[see] = o[b][see]; k &= ~free[b]; heal(q, k)
            put(a, (4, y + 15, 284, y + 54), t, size=26, ink=(255, 176, 28), rims=((3, BROWN),), least=.7)
        blank = old[n][34:46, 288:382] if n == 12 else old[n][340:352, 288:382]          # Dora, Riichi: plates without a reading
        for x, y, t in SMALL[n]:
            p = a[y:y + 34, x + 1:x + 93]; m = grow(light(p) < 112, 1); p[:12] = blank[:, 1:93]; b = np.s_[13:30, 2:89]; heal(p[b], m[b]); put(a, (x + 4, y + 12, x + 90, y + 31), t, size=14, ink=(76, 28, 8), least=.7)
    a = P['#12']
    for i, t in enumerate(VALUE):
        r = (386, 26 * i, 386 + (112 if i < 7 else 96 if i < 12 else 104), 26 * i + 26); ground(a, (383, r[1], 502, r[3])); put(a, r, t, size=17, ink=(150, 140, 196), rims=((3, (244, 232, 220)), (1.7, BROWN)), least=.68)
    for x, t in (386, 'Dora'), (430, 'Ura'): r = (x, 338, x + 44, 364); ground(a, r); put(a, r, t, size=17, ink=(255, 250, 235), rims=((2, BROWN),))


def ground(a, r):
    """flat dithered ground, taken from the free corner below right"""
    p = a[r[1]:r[3], r[0]:r[2]]; H, W = a.shape[:2]; p[:] = a[H - 40 + r[1] % 2:, r[0]:][:p.shape[0], :p.shape[1]]


def mahjong(P):
    a = P['#0']
    for i, (r, t, z) in enumerate((((328, 0, 512, 96), 'Pon', 74), ((328, 96, 512, 192), 'Chi', 74), ((328, 192, 512, 288), 'Kan', 74), ((283, 293, 512, 407), 'Draw', 78))): crystal(a, r, t, z, i)
    a = P['#16']
    for i, (r, t, z) in enumerate((((0, 8, 256, 112), 'Pon', 78), ((258, 8, 512, 112), 'Chi', 78), ((0, 124, 256, 216), 'Kan', 78), ((8, 216, 344, 320), 'Riichi', 78), ((0, 320, 256, 408), 'Ron', 78), ((264, 320, 512, 408), 'Tsumo', 78), ((8, 408, 489, 512), 'Double Riichi', 72))): crystal(a, r, t, z, 9 + i)
    a = P['#4']
    for r, t in (((1, 1, 55, 21), 'Tsumo'), ((57, 1, 96, 21), 'Ron'), ((1, 23, 55, 43), 'Riichi'), ((57, 23, 96, 43), 'Pon'), ((8, 45, 47, 65), 'Kan'), ((57, 45, 96, 65), 'Chi'), ((0, 66, 60, 88), 'Yes'), ((60, 66, 120, 88), 'No')): word(a, r, t, size=17)
    word(a, (82, 111, 128, 127), 'Menu', size=14)
    a = P['#6']
    for r in ((0, 0, 52, 34), (52, 0, 104, 34), (0, 34, 52, 68), (52, 34, 104, 68)): plate(a, (r[0] + 1, r[1] + 1, r[2] - 1, r[1] + 19), 'Special', 13)
    for x in 0, 64: plate(a, (x + 1, 78, x + 63, 99), 'Special', 15)
    a = P['#10']; rim = ((4, (255, 246, 240)), (2.5, BROWN))
    word(a, (0, 0, 96, 32), 'Tenpai', size=23, rims=rim, ink=(255, 136, 204)); word(a, (0, 32, 96, 64), 'Noten', size=23, rims=rim, ink=(85, 136, 255))
    for i, t in enumerate('ESWN'): word(a, (32 * i, 64, 32 * i + 32, 96), t, size=26, rims=((3, (255, 246, 240)), (2, BROWN)), ink=(255, 176, 0))
    word(a, (1, 97, 63, 121), 'Wareme', size=16, rims=((2, BROWN),), ink=(102, 255, 187), least=.7)
    a = P['#11']; ink = tuple(int(v) for v in a[a[..., 3] > 200][:, :3].mean(0)); a[:] = 0; line = np.zeros((32, 160, 4), np.uint8); two = line.copy()
    put(line, (0, 0, 160, 32), 'End on This Win', size=22, ink=ink, align='l', cy=15); put(two, (0, 0, 160, 32), 'Are you sure?', size=22, ink=ink, align='r', cy=15)
    a[:32], a[32:64, :32], a[64:96], a[32:64, 39:71] = line[:, :128], line[:, 128:], two[:, :128], two[:, 128:]; put(a, (0, 96, 128, 128), 'Nine Terminals', size=22, ink=ink, align='l', cy=111)
    a = P['#8']; cream = (255, 250, 230)
    b = a[3:26, 2:19]; b[..., :3] = np.median(a[3:26, 22:42, :3], (0, 1)); put(a, (1, 1, 21, 27), 'Left', font=C, size=18, ink=cream, least=.6)
    b = a[56:82, :20]; b[..., :3] = np.median(a[3:26, 22:42, :3], (0, 1)); put(a, (0, 56, 20, 82), 'Dora', font=C, size=18, ink=cream, least=.52)
    for y, t, c in (56, 'E', (0, 32, 140)), (84, 'S', (140, 0, 32)):
        e = a[y + 4:y + 24]; e[:, 76:79] = np.median(e[:, 76:79], 0); e[:, 125:128] = np.median(e[:, 125:128], 0); p = e[:, 79:125]; p[:] = np.median(a[y + 4:y + 24, 97:105], 1, keepdims=True); put(a, (78, y, 96, y + 28), t, size=19, ink=c, align='r')
    a = P['#13']; rim = ((2, (255, 250, 230)),)
    for r, t in ((2, 58, 46, 84), 'Total'), ((2, 86, 28, 112), 'han'), ((30, 86, 56, 112), 'fu'), ((58, 86, 84, 112), 'pts'): a[r[1]:r[3], 0 if r[0] == 2 else r[0]:r[2] + 2] = 0; put(a, r, t, size=17, ink=BROWN, rims=rim, least=.7)
    a = P['#15']; white = (255, 246, 232); violet = (150, 140, 196)
    for r in (32, 0, 128, 24), (0, 24, 128, 48): a[r[1]:r[3], r[0]:r[2]] = a[60 + r[1] % 2:][:24, r[0]:r[2]]
    put(a, (32, 0, 128, 24), 'Special x2', size=17, ink=violet, rims=((3, white), (1.7, BROWN)), least=.74)
    n = Image.new('L', (128, 24)); k = np.linspace(0, 1, 128)[None, :, None] > .865; put(a, (0, 24, 128, 48), 'Wareme+Special x4', font=C, size=18, rims=((3, white), (1.7, BROWN)), least=.74, fill=lambda m: np.where(np.broadcast_to(k, (24, 128, 1)), (255, 48, 0), (255, 176, 0)))
    hands(P)


def plate(a, r, t, size):
    """brass: the dark letters go, the shine stays"""
    x0, y0, x1, y1 = r; p = a[y0:y1, x0:x1]; q = p[..., :3].astype(int); L = light(p); m = grow((q[..., 1] * 100 < q[..., 0] * 80) | (L < 70), 1); m[:5, :5] = m[:5, -5:] = y0 > 76; heal(p, m, 2); put(a, (x0 + 3, y0, x1 - 3, y1), t, size=size, ink=BROWN, least=.72)


# --- the other files ----------------------------------------------------------------------------------------------------------------
def loading(P):
    a = P['#1']; c, bg = (255, 250, 230), tuple(int(v) for v in np.median(a.reshape(-1, 4), 0))
    for i, t in enumerate(('The line was cut', 'Now Loading', 'Restoring', 'Loading...', None, 'Save complete', 'Failed to save', 'File not found')):
        r = [0, 32 * i, 256, 32 * i + 32]
        if i == 2: r[0], r[2] = 66, 188
        a[r[1]:r[3], r[0]:r[2]] = bg
        if t: put(a, r, t, size=23, ink=c)
    put(a, (0, 128, 88, 160), 'Auto', size=23, ink=c, align='r'); put(a, (98, 128, 240, 160), 'Saving...', size=23, ink=c, align='l')          # the program also shows the right part alone
    a = P['#6']
    for y, t in (56, 'New Parts'), (80, 'New Color'): word(a, (0, y, 80, y + 24), t, size=17, ink=(68, 17, 0), rims=((1, (221, 153, 51)),))


def numbers(P):
    a = P['#0']
    for y in 36, 100, 164, 228:
        for x, X, t, f, z in (4, 44, 'Left', B, 16), (44, 68, 'cards', C, 16), (68, 92, 'pts', B, 14):
            p = a[y:y + 24, x:X]; q = p[(p[..., 3] > 200) & (light(p) < 90)][:, :3]; word(a, (x, y, X, y + 24), t, font=f, size=z, ink=tuple(int(v) for v in np.median(q, 0)), rims=((2 if X - x > 30 else 1.3, (255, 255, 255)),), least=.66)


def minigame(P):
    a = P['#7']; h = np.s_[:128]
    for y, t in (0, 'Game Start'), (64, 'Game Over'):
        p = a[y:y + 64]; s = (p[..., 3] > 240) & (p[..., 1] < 60); c = tuple(int(v) for v in np.median(p[s][:, :3], 0)); p[:] = 0; g = np.zeros_like(p); put(g, (0, 0, 256, 64), t, font=S, size=46, ink=(255, 255, 255), rims=((4, (255, 255, 255)),), cy=31); A = np.asarray(Image.fromarray(g[..., 3]).filter(ImageFilter.GaussianBlur(2.6)))
        p[..., :3] = 255; p[..., 3] = A; put(p, (0, 0, 256, 64), t, font=S, size=46, ink=c, rims=((1.5, (255, 255, 255)),), cy=31)
    a[128:134, 16:] = 0; p = a[136:168, 47:136]; q = p[(p[..., 3] > 200) & (light(p) > 150)][:, :3]; c = tuple(int(v) for v in np.median(q, 0)); p[:] = 0; put(a, (47, 137, 136, 168), 'Cancel\nconnection', size=15, ink=c, rims=((1.6, (51, 51, 68)),), align='l', lead=14, cy=152.5)
    a = P['#1']; w = np.concatenate([a[:32, 48:104], a[32:64, 88:118]], 1); W = np.s_[7:26, 1:-1]; m = light(w) > 45; b = w[W]; b[:] = np.median(b[light(b) < 45], 0); put(w, (1, 5, 85, 28), 'Cancel connection', font=C, size=14, ink=(255, 187, 238), least=.74); a[:32, 48:104], a[32:64, 88:118] = w[:, :56], w[:, 56:]


def lists(P):
    a = P['#1']
    for y, w, t in (0, 96, 'Mahjong'), (20, 96, 'Poker'), (60, 104, 'Detectives'), (80, 116, 'Lockers'), (100, 116, 'Home Page'): clear = a[y:y + 20, w:116]; clear[:] = clear * (w == 96); word(a, (6 if w < 116 else 0, y, w, y + 20), t, size=16)
    a = P['#4']
    for r, t in ((0, 0, 128, 20), 'Games and Period'), ((0, 20, 56, 40), 'Rules'), ((56, 20, 104, 40), 'Register'), ((0, 40, 74, 60), 'Register'), ((74, 40, 128, 60), 'Cancel'), ((0, 60, 56, 80), 'Tower'), ((56, 60, 112, 80), 'Stadium'), ((0, 80, 76, 101), 'Poker'), ((0, 101, 92, 121), 'Detectives'): word(a, r, t, size=15, least=.72)
    w = np.zeros((20, 48, 4), np.uint8); put(w, (0, 0, 48, 20), 'Mahjong', size=15, ink=BROWN, least=.66); a[20:40, 104:128], a[101:121, 102:126] = w[:, :24], w[:, 24:]          # see list_window


def list_window(d):
    """the two signs of mahjong stood 10 dots apart: now the halves of the word touch"""
    d = bytearray(d); n = 0
    for old, new in ((208, 213), (242, 237)):
        k = struct.pack('<2f', old, 104) + struct.pack('<2f', 24, 20); p = d.find(k)
        while p >= 0: struct.pack_into('<f', d, p, new); n += 1; p = d.find(k, p + 1)
    assert n == 2, n
    return bytes(d)


def sprites(P):
    a = P['#5']
    for r, t in ((0, 72, 128, 120), 'Waiwai\nPark'), ((0, 120, 128, 168), 'Bari-Bari\nTower'), ((0, 168, 128, 216), 'Guruguru\nStadium'), ((128, 72, 256, 120), 'Great Bath'), ((128, 120, 256, 168), 'Onsen\nTeahouse'), ((128, 168, 256, 216), 'Back to the\nOnsen Inn'): word(a, r, t, size=21, lead=22)
    a = P['#1']; w = np.concatenate([a[:64], a[64:]], 1); q = w[..., :3].astype(int); m = grow(q[..., 0] > q[..., 1] + 8, 3); heal(w, m, 1, 900); put(w, (8, 4, 248, 60), 'Tournament On!', size=31, ink=(247, 203, 82), rims=((6, (206, 186, 115)), (4.5, (181, 113, 66)))); a[:64], a[64:] = w[:, :128], w[:, 128:]
    for n in '#2', '#3', '#4': P[n][:] = a


def unique(P):
    a = P['#2']
    for i, t in enumerate(('Disconnect', 'OK', 'Disagree', 'Agree')): word(a, (8, 24 * i, 120, 24 * i + 24), t, size=18)
    for i in range(3): word(a, (40 * i, 104, 40 * i + 40, 128), 'No.%d' % (i + 1), size=16)


def ribbon(P):
    """running text over the map: 8 rows of 256 x 32 that follow each other"""
    a = P['#0']; w = np.concatenate([a[32 * i:32 * i + 32] for i in range(8)], 1)
    for y in range(32):
        if not 3 <= y < 29: w[y, 46:244] = w[y, 247]; w[y, 830:842] = w[y, 870]
    q = w[..., :3].astype(int); m = light(w) < 150; m[:, 46:244] |= (q[:, 46:244, 2] > q[:, 46:244, 1] + 8) & (q[:, 46:244, 1] < 225) & ((q[:, 46:244, 2] > 172) | (q[:, 46:244, 1] < 120)); m = grow(m, 2); m[:3] = m[29:] = False; m[:, :44] = m[:, 396:442] = False
    b = w[3:29]; heal(b, m[3:29], 5, 900)
    brown, dark = (85, 48, 40), (68, 40, 56)
    put(w, (46, 3, 134, 29), 'Welcome to', font=S, size=19, ink=brown, align='l')
    for x, X, t, c, e in (133, 214, 'Sakura', (238, 20, 85), dark), (210, 271, 'Wars', (110, 78, 215), dark), (266, 344, 'Online', (255, 170, 225), dark): put(w, (x, 3, X, 29), t, font=K, size=24, ink=c, rims=((1, e),))
    put(w, (342, 3, 366, 29), '!!', font=S, size=20, ink=brown, align='l')
    put(w, (480, 3, 1144, 29), 'Please mind your network manners, relax and have a great time!', font=S, size=22, ink=brown)
    put(w, (1204, 2, 1494, 29), '~ Long Days in the Imperial Capital ~', font=S, size=18, ink=(200, 40, 75), cy=14)
    put(w, (1590, 2, 1878, 29), '~ Elegant Days in Paris ~', font=S, size=20, ink=(0, 62, 140), cy=14)
    for i in range(8): a[32 * i:32 * i + 32] = w[:, 256 * i:256 * i + 256]


FILES = {'LOADING.PVM': loading, 'MAHJONG.PVM': mahjong, 'MG_NUMBER.PVM': numbers, 'MINI_GAME.PVM': minigame, 'NET_MAP_LIST.PVM': lists, 'NET_MAP_SPRITE.PVM': sprites, 'NET_UNIQUE.PVM': unique}


def redraw(f, d, art): P = on_pics.Pics(f, d); art(P.S); return P.done()


def net_map2_pictures(data): return redraw('NET_MAP2.BIN', data, ribbon)


def exe_pictures(data): return data          # 1ST_READ.BIN holds no pictures


def pictures(read): return {f: redraw(f, read(f), art) for f, art in FILES.items()} | {'NET_MAP_LIST.CSB': list_window(read('NET_MAP_LIST.CSB'))}


if __name__ == '__main__':
    import ex; from gdi import Gdi
    g = Gdi(ex.disc('ont')); os.makedirs(ROOT + '/work/ons', exist_ok=True); new = pictures(g.read)
    d = g.read('NET_MAP2.BIN'); new['NET_MAP2.BIN'] = net_map2_pictures(d)
    for f, b in new.items():
        assert len(b) == len(g.read(f)), f
        if f.endswith('.CSB'): continue
        A, E = on_pics.Pics(f, g.read(f)).S, on_pics.Pics(f, b).S
        for k in A:
            if (A[k] == E[k]).all(): continue
            h, w = A[k].shape[:2]; z = 1 if w > 256 else 2 if w > 128 else 4; im = Image.new('RGBA', (2 * w + 6, h), (90, 110, 140, 255))
            for i, x in enumerate((A[k], E[k])): im.alpha_composite(Image.fromarray(x), (i * (w + 6), 0))
            im.convert('RGB').resize((im.width * z, h * z), 0).save('%s/work/ons/pvmh-%s-%s.png' % (ROOT, f.split('.')[0], k.strip('#')))
