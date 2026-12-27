"""Online: pictures of the PVM files OOHIROMA .. VM_SELECT and the disc label (0GDTEX.PVR) in English. pictures(read) -> {file name: new bytes}; CLI: check sheets work/ons/pvmo-*.png (Japanese left, English right)
The rectangles are the pieces the program draws; they come from the .CSB file of the same name: number of sprites; for each: place of its NJSP, place of its NJCS (animation), number of textures, their numbers.
NJSP: quads of 64 bytes from +72 on: flags + texture (index into the sprite's list), x, y (centre), w, h, order, centre, 4 colours, u0 v0 u1 v1 (0..1)."""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import on_pics
from sw3_gfx import B, C, K, ROOT, S, fill
Z = 8
WHITE, BLACK = (255, 255, 255), (0, 0, 0)


# --- drawing ----------------------------------------------------------------------------------------------------------------------
def font(f, size): return ImageFont.truetype(f, round(size * Z))


def fit(L, w, f, size, bold=0, track=0, tall=0):
    """(font, size, squeeze, boldness) for the lines L in w dots: a little narrower first, then the condensed face, then smaller; tall = keep the height, squeeze to this or more"""
    if tall: T = [(f, size, .4, bold)]
    elif f == B: T = [(B, size, .84, bold), (B, size - 1, .84, bold)] + [(C, size + 1 - i / 2, .84, .22 + bold) for i in range(round(size))]
    else: T = [(f, size - i / 2, .8, bold) for i in range(round(size))]
    for g, z, least, b in T:
        m = max(font(g, z).getlength(t) / Z + 2 * b + track * (len(t) - 1) for t in L)
        if m * least <= w: return g, z, min(tall or 1, w / m), b
    raise ValueError(L)


def letters(size, r, t, z, align='c', f=B, cy=None, step=None, bold=0, track=0, pad=1, rim=0, drop=True, tall=0):
    """mask (0..1) of the picture's size with the text t (lines) in the rectangle r; align: c l r, or z = first line left, last line right; cy = middle of the capitals (default: middle of r)"""
    x0, y0, x1, y1 = r; L = t.split('\n'); room = x1 - x0 - 2 * pad - 2 * rim; g, z, q, b = fit(L, room, f, z, bold, track, tall); G = font(g, z); cap = -G.getbbox('H', anchor='ls')[1] / Z; step = step or z * 1.12
    M = Image.new('L', ((x1 - x0) * Z * 4, (y1 - y0) * Z)); base = (cy if cy is not None else (y0 + y1) / 2) - y0 + cap / 2 - step * (len(L) - 1) / 2; low = G.getbbox(L[-1], anchor='ls')[3] / Z + b + rim
    if drop: base = min(base, y1 - y0 - low - step * (len(L) - 1))          # tails stay inside
    base = round(base * 2) / 2; out = np.zeros((y1 - y0, x1 - x0))
    for i, l in enumerate(L):
        M.paste(0, (0, 0) + M.size); D = ImageDraw.Draw(M); x = (b + 2) * Z
        for c in (l if track else [l]): D.text((x, (base + i * step) * Z), c, 255, font=G, anchor='ls', stroke_width=round(b * Z)); x += G.getlength(c) + track * Z
        w = (x / Z - track + b - 2) * q; n = round(M.width / Z * q); m = M.resize((n, y1 - y0), Image.BOX); a = align if align != 'z' else ('l' if i == 0 else 'r')
        at = {'l': pad + rim, 'c': (x1 - x0 - w) / 2, 'r': x1 - x0 - pad - rim - w}[a] - 2 * q; m = m.transform((x1 - x0, y1 - y0), Image.AFFINE, (1, 0, -at, 0, 1, 0), Image.BILINEAR); out = np.maximum(out, np.asarray(m) / 255)
    if q < .75 and not tall: print('narrow', t, z, q)
    if g == C and z < 11: print('small', repr(t), z, round(q, 2))
    o = np.zeros(size); o[y0:y1, x0:x1] = out; return o


def grown(m, n):
    """mask with n dots more on every side (round)"""
    im = Image.fromarray((m * 255).astype('u1')); im = im.resize((im.width * 4, im.height * 4), Image.BICUBIC); k = round(n * 4); a = np.asarray(im).astype(float); o = a.copy()
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            if dx * dx + dy * dy <= k * k: o = np.maximum(o, np.roll(a, (dy, dx), (0, 1)))
    return np.asarray(Image.fromarray(o.astype('u1')).resize(m.shape[::-1], Image.BOX)) / 255


def over(a, m, c):
    """colour c (or picture) with the mask m onto the RGBA array a, in place"""
    p = a.astype(float); al = p[..., 3] / 255; A = m + al * (1 - m); rgb = (np.asarray(c, float)[..., :3] * m[..., None] + p[..., :3] * (al * (1 - m))[..., None]) / np.maximum(A, 1e-6)[..., None]
    hit = m > 0; a[hit] = np.dstack([rgb, A * 255]).round().clip(0, 255).astype('u1')[hit]


def most(p): u, n = np.unique(p.reshape(-1, p.shape[-1]), axis=0, return_counts=True); return u[n.argmax()]


def wipe(a, r):
    """lettering in r away: clear ground, or the plate row by row -> colour of the lettering"""
    x0, y0, x1, y1 = r; p = a[y0:y1, x0:x1]; see = p[..., 3] < 128
    if see.mean() > .2: ink = most(p[~see])[:3] if (~see).any() else BLACK; p[:] = 0; return tuple(int(v) for v in ink)
    q = p[..., :3].astype(int); bg = most(q); far = np.abs(q - bg).max(-1) > 60; ink = most(q[far]) if far.any() else BLACK; hit = np.asarray(Image.fromarray((np.abs(q - bg).max(-1) > 26).astype('u1') * 255).filter(ImageFilter.MaxFilter(3))) > 0; hit &= ~see
    for y in range(y1 - y0): p[y, hit[y]] = most(p[y][~hit[y]]) if (~hit[y]).any() else np.append(bg, 255)
    return tuple(int(v) for v in ink)


def put(a, r, t, z=17, ink=None, clean=None, **k):
    """the lettering in r becomes t; clean = rectangle to clean when it isn't r"""
    c = wipe(a, clean or r)
    if t: over(a, letters(a.shape[:2], r, t, z, **k), ink or c)


# --- the files --------------------------------------------------------------------------------------------------------------------
def oohiroma(P):
    a = P['#3']
    for y in 208, 232: put(a, (193, y, 238, y + 19), 'Move', 16, clean=(192, y, 240, y + 19), ink=(238, 102, 68) if y == 208 else (136, 0, 0))
    a = P['#4']
    for i, t in enumerate(('Koi-koi', 'Daifugo', 'Poker', 'Mahjong', 'Chat', 'Great Bath', 'My Room', 'Bromide Trade', 'Special Mahjong', 'Pair Koi-koi')): put(a, (0, 24 * i + 4, 110, 24 * i + 23), t, 17, clean=(0, 24 * i + 3, 112, 24 * i + 24))
    put(a, (232, 97, 248, 112), 'P', 15, cy=104.5)
    a = P['#5']; put(a, (36, 67, 90, 87), 'Leave', 17); put(a, (36, 122, 92, 142), 'Leave', 17, clean=(36, 121, 92, 144))
    def plate(a, x, y, w, t):
        ink = wipe(a, (x, y, x + w + 1, y + 20)); m = letters(a.shape[:2], (x, y, x + w, y + 20), t, 17); over(a, np.roll(m, (1, 1), (0, 1)), BLACK); over(a, np.roll(m, (-1, -1), (0, 1)) * .8, (255, 238, 204)); over(a, m, COL[y < 160 and w > 100 or y == 64])
    COL = {True: (255, 0, 136), False: (102, 68, 221)}
    plate(a, 0, 144, 163, 'Close & Join'); plate(a, 0, 168, 163, 'Close & Join'); a = P['#7']
    for y in 64, 88: plate(a, 80, y, 69, 'Knock'); plate(a, 152, y, 69, 'Join')


def window(P):
    a = P['#1']
    for r, t in (((0, 72, 240, 96), 'Back to Kept Style'), ((0, 96, 224, 120), 'Back to Style at Entry'), ((0, 120, 216, 144), 'Use This Style'), ((0, 144, 136, 168), 'Current Style:'), ((136, 144, 160, 168), ''), ((0, 168, 160, 192), 'Keep It'), ((0, 192, 136, 216), 'Show List'), ((136, 192, 160, 216), '')): put(a, r, t, 19, f=S)
    for i, t in enumerate(('Face\nShape', 'Front\nHair', 'Back\nHair', 'Eyes', 'Brows', 'Mouth', 'Nose', 'Ears', 'Beard', 'Cheeks', 'Glasses', 'Option')):
        x, y = 160 + 32 * (i % 3), 160 + 24 * (i // 3); put(a, (x, y, x + 32, y + 24), t, 12, f=C, bold=.35, step=10.5, pad=0)
    r = 0, 232, 112, 256; ink = wipe(a, r); m = letters(a.shape[:2], r, 'Usable Parts', 18, f=S, rim=2); over(a, grown(m, 1.8), WHITE); over(a, m, (85, 17, 0))
    a = P['#6']; put(a, (209, 1, 255, 23), 'Keep', 15); put(a, (209, 25, 255, 47), 'Restore', 15); a = P['#11']
    for i, (l, t) in enumerate((('Brows', 'Face Shape'), ('Nose', None), ('Mouth', 'Front Hair'), ('Beard', 'Finish'), ('Cheeks', 'Glasses'), ('Ears', 'Body'), ('Eyes', 'Back Hair'), (None, 'Option'))):
        y = 24 * i
        if l: put(a, (128, y, 176, y + 24) if i != 6 else (136, y, 168, y + 24), l, 17, f=S)
        if t: put(a, (176, y, 256, y + 24), t, 17, f=S)
    put(a, (200, 200, 256, 224), 'Before', 16, f=S); put(a, (176, 232, 256, 256), 'Current Style', 15, f=S)


def genkan(P):
    a = P['#0']
    for i, (x0, x1, t) in enumerate(((22, 220, 'New Game'), (94, 276, 'Continue'), (60, 244, 'From Last Game'), (12, 188, 'Trial'), (82, 284, 'Home Page'), (48, 246, 'File Recovery'))):
        for y, c in ((0, (153, 51, 51)), (256, (34, 102, 34))): y += 40 * i; put(a, (x0, y + 6, x1, y + 33), t, 23, ink=c, cy=y + 19, pad=6, clean=(x0 + 3, y + 4, x1 - 3, y + 34))


def maps(P):
    a = P['#2']
    for i, t in enumerate(('Mahjong', 'Poker', None, 'Onsen Police', 'Lockers', 'Home Page')):
        if t: put(a, (0, 20 * i, 96 if i == 0 else 116, 20 * i + 20), t, 17, clean=(0, 20 * i, 97 if i == 0 else 128, 20 * i + 20))


def sprite(P):
    a = P['#0']
    for r, t, z in (((10, 11, 230, 39), 'To Onsen Netland', 24), ((10, 71, 138, 99), 'Lockers', 24), ((10, 128, 134, 175), 'Meet\nthe Staff', 21), ((0, 192, 128, 216), 'Home Page', 21), ((0, 216, 128, 240), 'Onsen Guide', 21), ((128, 192, 240, 240), 'Solo\nGame', 21)): put(a, r, t, z)


def softkey(P):
    a = P['#1']
    for y in 112, 134:
        for x, t in (57, 'Conv.'), (91, 'Space'): put(a, (x, y, x + 28, y + 17), t, 13, f=C, bold=.3, pad=0, ink=(85, 34, 0))
    for y in 111, 133, 155: put(a, (157, y + 1, 183, y + 19), 'A', 19, clean=(160, y, 182, y + 20))


def staff(P):
    for n, r, t in (('#2', (0, 6, 224, 32), 'Network System Support'), ('#2', (0, 104, 192, 126), 'Network Service Support'), ('#3', (0, 9, 128, 28), 'Sound Production Support')): put(P[n], r, t, 17)


DAIFUGO = 'Revolution', 'Reversal', 'Jo-Killer', 'Stepping Stone', 'Sequence', 'Fall', None, 'Five of a Kind', 'Royal Flush', 'Straight Flush', 'Four of a Kind'
HANAFUDA = 'Five Brights', 'Four Brights', 'Rainy Four Brights', 'Double Teshi', 'Chaff'
YAKU = ('Blessing of Earth', 'All Honors', 'Big Three Dragons', 'All Terminals', 'Little Four Winds', 'Four Concealed', 'Thirteen Orphans', 'Nine Gates'), ('Blessing of Heaven', 'All Green', 'Big Wheels', 'Four Kans', 'Big Four Winds', 'Four Concealed, Pair', 'Pure Thirteen Orphans', 'Pure Nine Gates')


def yaku(a, x, y, t, c): put(a, (x + 2, y + 1, x + 114, y + 19), t, 15.5, ink=c, cy=y + 9.5, pad=2, drop=False, clean=(x + 1, y + 1, x + 115, y + 19))


def result(P):
    put(P['#6'], (0, 96, 128, 128), 'Tournament Stamps', 19, f=S, cy=112)
    for n, c in ('#16', (51, 68, 153)), ('#18', (221, 17, 34)):
        for i, t in enumerate(DAIFUGO):
            if t: y = 24 * i - 8 * (i > 6); yaku(P[n], 0, y, t, c)
        for i, t in enumerate(HANAFUDA): yaku(P[n], 128, 24 * i, t, c)
    for n, c in ('#17', (51, 68, 153)), ('#19', (221, 17, 34)):
        for x, T in zip((0, 128), YAKU):
            for i, t in enumerate(T): yaku(P[n], x, 24 * i, t, c)
    a = P['#7']; paper, green = (255, 255, 230), (90, 131, 41)          # marks of the games: K K, D, P, M, M
    for x0, y0, x1, y1 in (5, 11, 15, 27), (16, 4, 27, 22): a[y0:y1, x0:x1, :3] = paper; over(a, letters((32, 32), (x0 - 1, y0, x1 + 1, y1), 'K', 15, pad=0), green)
    disc = np.hypot(*(np.mgrid[:32, :32] - 15.5))
    for n, ground, ink, t, r in ('#8', (238, 136, 34), WHITE, 'D', 13.4), ('#9', WHITE, (34, 85, 255), 'P', 12), ('#10', (204, 51, 34), WHITE, 'M', 12.5), ('#11', (222, 105, 197), WHITE, 'M', 13.4): a = P[n]; a[disc < r, :3] = ground; a[5:28, 4 + (n == '#11'):28, :3] = a[5:28, 4 + (n == '#11'):28, :3] if n == '#9' else ground; over(a, letters((32, 32), (0, 0, 32, 32), t, 24, cy=15.5), ink)


def effect(P):
    a = P['#0']; a[:160, :240] = 0; big = dict(ink=WHITE, bold=.5)
    put(a, (0, 0, 240, 80), 'CHOOSE', 62, align='r', pad=6, **big); put(a, (0, 80, 240, 160), 'A SKILL', 62, align='l', pad=6, **big)
    a = P['#1']; y = 200          # four words in a checkerboard of squares
    for x0, x1, t in ((8, 108, 'THE'), (108, 208, 'CULPRIT'), (212, 308, 'SHOWS'), (312, 412, 'UP!')): put(a, (x0, y, x1, y + 96), t, 74, f=C, bold=1.6, pad=2, tall=.8, ink=WHITE, clean=(x0 if x0 > 8 else 0, y - 4, x1, y + 98))
    a = P['#3']          # two squares, a gap of 8 dots between them, the figure in the middle, two squares
    for r, t, al in (((0, 0, 100, 100), 'CULP', 'r'), ((100, 0, 204, 100), 'RIT', 'l'), ((204, 0, 304, 100), 'CAU', 'r'), ((304, 0, 404, 100), 'GHT', 'l')): put(a, r, t, 80, f=C, bold=1.6, align=al, track=5, pad=0, tall=.68, ink=WHITE)
    a = P['#4']
    for i, t in enumerate('FAIL'): put(a, ((0, 100, 204, 304)[i], 0, (100, 204, 304, 404)[i], 99), t, 104, **big)
    a = P['#5']
    for r, t in (((196, 248, 300, 348), 'BY'), ((300, 248, 400, 348), 'BUS'), ((412, 304, 512, 404), 'BY'), ((412, 408, 512, 508), 'TRAIN')): put(a, r, t, 80, f=C, bold=1.6, pad=3, tall=.8, ink=WHITE, clean=(r[0], r[1], r[2], r[3] + 2))
    put(a, (0, 352, 408, 432), 'SECRET', 78, **big); put(a, (0, 432, 384, 512), 'CAN’T MOVE', 70, **big)
    dash(P['#6']); a = P['#7']
    for r, t, z in (((0, 0, 208, 60), 'Double Move', 40), ((0, 60, 212, 116), 'Double Train', 40), ((0, 120, 204, 180), 'Double Bus', 40), ((0, 180, 236, 232), 'Double Dash', 40), ((0, 236, 240, 288), 'Double Slip', 40), ((240, 220, 448, 284), 'Dash', 46), ((364, 48, 480, 104), 'Charge', 34),
                    ((220, 352, 448, 408), 'Patrol Car', 40), ((0, 288, 184, 348), 'Back Road', 40), ((216, 52, 364, 116), 'Checkpoint', 34), ((184, 284, 368, 344), 'Far', 46), ((368, 284, 492, 344), 'Checkpoint', 34), ((0, 348, 220, 400), 'Block Move', 40), ((0, 404, 220, 456), 'Stop Trains', 40),
                    ((0, 460, 220, 512), 'Stop Buses', 40), ((208, 0, 352, 48), 'Tracker', 36), ((220, 408, 316, 456), 'Signal:', 30), ((316, 408, 400, 456), 'Yes', 34), ((404, 408, 500, 456), 'No', 34), ((204, 118, 412, 168), 'Questioning', 40), ((220, 460, 340, 504), 'Witness:', 30), ((340, 460, 416, 504), 'Yes', 32), ((416, 460, 500, 504), 'No', 32)):
        put(a, r, t, z, ink=WHITE, bold=.3, pad=2, tall=1, clean=(220, 348, 448, 408) if t == 'Patrol Car' else None)
    a = P['#11']; m = letters((64, 192), (0, 0, 192, 64), 'TURN', 66, bold=.5, track=3)          # three squares side by side on the screen
    for x, (u, v) in enumerate(((0, 0), (64, 0), (0, 64))): a[v:v + 64, u:u + 64] = 0; k = np.zeros((128, 128)); k[v:v + 64, u:u + 64] = m[:, 64 * x:64 * x + 64]; over(a, k, WHITE)


def dash(a): put(a, (194, 120, 512, 214), 'DASH', 96, ink=WHITE, bold=.5)


def city(P):
    a = P['#1']
    for i, (l, t) in enumerate((('Full Map', 'Manhole'), ('Zoom Map', 'Helicopter'), ('Show None', 'Show All'), ('Train', 'Dash'), ('Bus', None), ('Skill List', None))):
        put(a, (0, 72 + 24 * i, 84, 96 + 24 * i), l, 17, ink=WHITE)
        if t: put(a, (84, 72 + 24 * i, 168, 96 + 24 * i), t, 17, ink=WHITE)
    a = P['#2']
    for r, t, z in ((0, 0, 118, 32), 'Skill Used', 21), ((0, 32, 60, 66), 'Done', 21): wipe(a, r); m = letters(a.shape[:2], r, t, z, rim=4, cy=(r[1] + r[3]) / 2); g = grown(m, 3.6); over(a, g, BLACK); over(a, m, WHITE)
    dash(P['#7']); a = P['#13']; ink = (255, 221, 136), (221, 204, 153), (119, 102, 51)
    for i, T in enumerate((('View Map', 'Use Skill', 'Don’t Use'),) * 3 + (('Set Skill',) * 3, ('End',) * 3)):
        for j, t in enumerate(T): put(a, (84 * j + 4, 32 * i + 101, 84 * j + 80, 32 * i + 122), t, 17, ink=ink[i if i < 3 else j], clean=(84 * j + 3, 32 * i + 101, 84 * j + 82, 32 * i + 122))
    a = P['#14']
    for i in range(3): put(a, (56, 32 * i + 5, 100, 32 * i + 26), 'Done', 17, ink=ink[i]); put(a, (108, 32 * i + 5, 212, 32 * i + 26), 'Learn Skill', 17, ink=ink[i])
    for r, t in ((2, 121, 126, 143), 'Detective'), ((130, 121, 254, 143), 'Skills Used'), ((130, 145, 254, 167), 'Culprit'), ((1, 228, 203, 249), 'Skill exp needed to learn it'): put(a, r, t, 17, ink=(221, 187, 119))


FILES = ('Save', 'Load', 'Make New', 'Rename')
SMALL = [((0, 0, 128, 20), 'By Stamp:'), ((128, 0, 240, 20), 'By Stamp'), ((128, 20, 240, 40), 'By Name'), ((128, 40, 240, 60), 'By Trades'), ((128, 60, 240, 80), 'By Date'), ((128, 80, 240, 100), 'By Net Depth'),
         ((0, 100, 152, 120), 'Copy All Cards'), ((0, 120, 152, 140), 'Move All Cards'), ((0, 140, 152, 160), 'Remove All Stamps'), ((0, 160, 152, 180), 'Delete All Cards'), ((0, 60, 128, 80), 'Remove Stamp')]
BUTTONS = [((152, 100, 192, 120), 'Sort'), ((152, 120, 192, 140), 'All'), ((152, 140, 192, 160), 'Switch'), ((192, 100, 232, 120), 'Wire'), ((192, 120, 232, 140), 'Search'), ((192, 140, 232, 160), 'Note'), ((192, 160, 232, 180), 'View'), ((192, 180, 236, 200), 'Copy'), ((192, 200, 232, 220), 'Move'),
           ((0, 180, 72, 200), 'Solo'), ((73, 180, 117, 200), 'Net'), ((104, 200, 160, 220), 'Close'), ((0, 220, 120, 240), 'Room Members'), ((192, 220, 248, 238), 'Yes'), ((192, 238, 248, 256), 'No'), ((132, 240, 192, 256), 'Updated'), ((0, 200, 40, 220), 'Room'), ((41, 200, 102, 220), 'Total'), ((132, 220, 152, 240), 'F')]


def lists(a):
    """TETYOU and VM_SELECT hold this one in two colours. "By Stamp:" ends before x = 88: it stands alone in front of Copy and Move, too"""
    ink = wipe(a, (0, 0, 88, 20)); a[:20] = 0; a[20:100, :240] = 0; a[180:200, 117:170] = 0; a[220:240, 152:192] = 0; a[:32, 240:] = 0          # ..., counters without a word in English
    for i, t in enumerate(('Search', 'Wire', 'View', None, 'Delete')):
        if t: put(a, (0, 20 * i, 88, 20 * i + 20), 'By Stamp:', 17, ink=ink, align='l', pad=2); put(a, (88, 20 * i, 128, 20 * i + 20), t, 17, ink=ink, align='l', pad=0)
    for r, t in SMALL[1:]: put(a, r, t, 17, ink=ink, align='l', pad=2)
    for r, t in BUTTONS: put(a, r, t, 17, ink=ink, pad=0 if r[2] - r[0] < 45 else 1)


def two(a, x, y, t, ink):
    """button of 84 x 38 dots"""
    put(a, (x, y, x + 84, y + 38), t, 17, ink=ink, step=18, cy=y + 19)


def notebook(P):
    ink = 85, 17, 0; a = P['#11']; put(a, (0, 98, 50, 118), 'Left:', 17, ink=ink, align='r', pad=3); put(a, (50, 98, 114, 118), 'blocks', 17, ink=ink, align='l', pad=3)
    a = P['#17']
    for r, t in (((52, 120, 176, 138), 'View Full Record'), ((52, 138, 110, 156), 'Name'), ((112, 138, 170, 156), 'Points'), ((52, 156, 124, 174), 'Last Update'), ((52, 174, 88, 192), 'Prev.'), ((88, 174, 124, 192), 'Next'), ((52, 192, 87, 210), 'Rank'), ((87, 192, 136, 210), 'Entry'), ((52, 210, 126, 228), 'Min. Games'), ((52, 228, 90, 246), 'Period'), ((92, 228, 136, 246), 'Rank')):
        put(a, r, t, 16, ink=ink, pad=0 if r[2] - r[0] < 40 else 1)
    a = P['#18']; a[:208, :252] *= 1; top = a[193:209, 169:197].copy()
    for i, t in enumerate((None, None, None, None, None, None, 'Check\nRules', 'Show\nNames', 'View Room\nMembers', 'Leader\nCommands', 'Music\nSettings', 'View\nCards', 'Organize\nCard File', 'Save\nFile A', 'Load\nFile A', 'Make New\nFile A', 'Rename\nFile A')):
        if t: two(a, 84 * (i % 3), 38 * (i // 3), t, ink)
    a[:76, :252] = 0; put(a, (15, 8, 67, 28), 'Mailbox', 17, ink=ink, pad=0)          # its second halves also stand in front of "Mailbox", without the first line
    for x, y, l, t, u in ((84, 0, 'By Card:', 'Search', 129), (168, 0, 'By Card:', 'Wire', 214), (0, 38, 'By Card:', 'Note', 45), (84, 38, 'By Name:', 'Search', 129), (168, 38, 'By Name:', 'Wire', 214)):
        put(a, (x, y, x + 84, y + 18), l, 17, ink=ink, align='l', pad=3); put(a, (u, y + 18, u + 36, y + 38), t, 17, ink=ink, pad=0)
    a[193:209, 169:197] = top; put(a, (168, 210, 256, 228), 'Communication', 17, ink=ink)
    for i, t in enumerate(('Room', 'Cards', 'Player', 'Settings', 'Onsen')): put(a, (50 * i, 228, 50 * i + 50, 248), t, 17, ink=ink, pad=2)
    a = P['#20']
    for i, t in enumerate(('Card\nSettings', 'Card Trade\nSettings', 'Records', 'Profile\nSettings', 'Player\nInfo', 'System', 'Speech\nBubble', 'F Keys', 'Sound', 'Network', None, None, None, None, 'Channel', 'Title Mark\nInfo', 'Quit')):
        if t: two(a, 84 * (i % 3), 38 * (i // 3), t, ink)
    for r, t in (((103, 123, 151, 143), 'Mahjong'), ((173, 123, 247, 143), 'Poker'), ((84, 161, 118, 181), 'Onsen'), ((118, 161, 168, 181), 'Police'), ((168, 190, 206, 210), 'Wire'), ((210, 190, 248, 210), 'Reply'), ((168, 210, 208, 230), 'Delete'), ((0, 228, 52, 248), 'Comm.'), ((52, 228, 104, 248), 'Stadium'), ((106, 230, 204, 250), 'View Card')):
        put(a, r, t, 17, f=C if r[1] == 161 else B, bold=.22 * (r[1] == 161), ink=ink, clean={103: (98, 121, 156, 143), 210: (206, 190, 248, 210)}.get(r[0]), pad=0 if r[2] - r[0] < 45 else 1)
    lists(P['#21']); a = P['#28']
    for i, t in enumerate(('Quit\nSolo Game', 'Disconnect', 'Quit Guruguru\nOnsen 2', 'Copy\nCards', 'Move\nCards', 'Save\nFile B', 'Load\nFile B', 'Make New\nFile B', 'Rename\nFile B')): two(a, 84 * (i % 3), 38 * (i // 3), t, ink)
    a[114:234] = 0; a[234:254, :80] = 0          # pieces that stand side by side: see MOVES
    for r, t, al in (((0, 114, 40, 134), 'Chiho', 'c'), ((40, 114, 80, 134), 'Tenho', 'c'), ((80, 114, 140, 134), '4 Conceal’d', 'c'), ((140, 114, 180, 134), ', Pair', 'l'), ((0, 134, 60, 154), 'All Honors', 'c'), ((60, 134, 120, 154), 'All Green', 'c'), ((120, 134, 180, 154), '3 Dragons', 'c'), ((180, 134, 240, 154), 'Big Wheels', 'c'),
                     ((0, 154, 60, 174), 'Terminals', 'c'), ((60, 154, 120, 174), '4 Kans', 'c'), ((120, 154, 180, 174), 'Little Winds', 'c'), ((180, 154, 240, 174), 'Big Winds', 'c'), ((0, 174, 40, 194), 'Pure', 'r'), ((40, 174, 120, 194), '13 Orphans', 'c'), ((120, 174, 200, 194), 'Nine Gates', 'c'), ((200, 174, 240, 194), 'Bus', 'c'),
                     ((0, 194, 24, 214), 'Far', 'r'), ((24, 194, 100, 214), 'Checkpoint', 'c'), ((100, 194, 170, 214), 'Dash', 'c'), ((180, 194, 256, 214), 'Patrol Car', 'c'), ((0, 214, 40, 234), 'Train', 'c'), ((40, 214, 100, 234), 'Back Road', 'c'), ((100, 214, 160, 234), 'Tracker', 'c'), ((160, 214, 200, 234), 'Stop', 'c'),
                     ((200, 214, 220, 234), '2x', 'c'), ((0, 234, 80, 254), 'Questioning', 'c')): put(a, r, t, 17, f=C if t == 'Far' else B, bold=.22 * (t == 'Far'), ink=ink, align=al, pad=0 if r[2] - r[0] < 70 else 1)
    a = P['#39']
    for y, c in (0, (255, 170, 0)), (46, (255, 255, 204)):
        put(a, (39, y + 4, 79, y + 43), 'New\nFile', 18, ink=c, step=18); put(a, (84, y + 4, 125, y + 22), 'Prev.', 17, ink=c if y == 0 else (255, 221, 102)); dark = most(a[y + 4:y + 40, 84:125]); a[y + 2:y + 5, 87:124] = dark; a[y + 21:y + 25, 86:102] = dark


MOVES = {(651, 652): {(0, 114): (228,), (20, 114): (248,)}, (653, 654): {(40, 114): (372,), (60, 114): (392,)},          # Chiho, Tenho: without the gap
         (695, 696): {(60, 194): (238, 76, (24, 194, 100, 214)), (80, 194): (285, 20, (220, 214, 240, 234))},          # Checkpoint: one piece, the second one shows nothing
         (683, 684): {(200, 214): (202,), (100, 194): (249,)}, (685, 686): {(200, 214): (358,), (200, 174): (390,)}, (687, 688): {(200, 214): (214,), (0, 214): (246,)},          # 2x in front
         (699, 700): {(160, 214): (218,), (0, 214): (258,)}, (701, 702): {(160, 214): (362,), (200, 174): (400,)}}          # Stop in front


def moved(d):
    """TETYOU.CSB: pieces of picture 28 in the English order"""
    d = bytearray(d); p = 4; E = []
    for s in range(struct.unpack_from('<I', d)[0]): a, b, n = struct.unpack_from('<3I', d, p); E.append((a, b, struct.unpack_from('<%dI' % n, d, p + 12))); p += 12 + 4 * n
    for S_, M in MOVES.items():
        for s in S_:
            a, b, ids = E[s]; q = d.index(b'NJSP', a, b); z, = struct.unpack_from('<I', d, q + 4); left = dict(M)
            for o in range(q + 72, q + 8 + z, 64):
                if ids[d[o]] != 28: continue
                u, v = (round(x * 256) for x in struct.unpack_from('<2f', d, o + 48)); x, w, r = (left.pop((u, v), ()) + (None,) * 3)[:3]
                if x: struct.pack_into('<f', d, o + 4, x)
                if w: struct.pack_into('<f', d, o + 12, w); struct.pack_into('<4f', d, o + 48, *(c / 256 for c in r))
            assert not left, (s, left)
    return bytes(d)


def memory(P):
    a = P['#0']; back = a.copy(); hit = np.zeros((256, 256), bool); dark = back[..., :3].astype(int).sum(-1) < 480; a[224:237, 73:75] = 0; a[224:237, 75:79] = back[224:237, 82:78:-1]
    for x0, x1 in (76, 128), (194, 256): hit[136:155, x0:x1] = dark[136:155, x0:x1]
    hit = np.asarray(Image.fromarray(hit.astype('u1') * 255).filter(ImageFilter.MaxFilter(3))) > 0; clear = back[136:155, 6:12]
    for y, x in zip(*np.nonzero(hit)):          # the grain of the paper comes from the same row, further to the side
        k = next((d for n in range(1, 190) for d in (n, -n) if 76 <= x + d < 126 and not hit[y, x + d]), None); a[y, x] = back[y, x + k] if k is not None else back[y, 79 + (x + y) % 40] if not hit[y, 79 + (x + y) % 40] else back[y, 124]
    for r, t, al in ((74, 135, 128, 157), 'Left:', 'r'), ((193, 135, 256, 157), 'Blocks', 'c'): over(a, letters(a.shape[:2], r, t, 17, align=al, pad=3), (102, 51, 17))
    lists(P['#2']); a = P['#3']; put(a, (0, 98, 50, 118), 'Left:', 17, align='r', pad=3); put(a, (50, 98, 114, 118), 'blocks', 17, align='l', pad=3)
    for n, T in ('#4', ((0, 'System\nFile'), (46, 'Card\nFile'))), ('#6', ((36, 'New\nFile'), (82, 'New\nGame'))):
        for x, t in T:
            for y in 0, 46:
                q = P[n][y + 2:y + 43, x + 2:x + 44]; low = q[..., :3].min(-1).astype(int); ink = np.asarray(Image.fromarray(((low > np.median(low[low < 150]) + 34) * 255).astype('u1')).filter(ImageFilter.MaxFilter(3))) > 0
                for i in range(len(q)): q[i, ink[i]] = most(q[~ink]) if 5 < i < 36 or ink[i].all() else most(q[i][~ink[i]])
                over(P[n], letters(P[n].shape[:2], (x + 3, y + 3, x + 42, y + 42), t, 18, bold=.2, f=C, step=18, pad=1), WHITE)


# --- the disc ---------------------------------------------------------------------------------------------------------------------
def shade(shape, r, top, low):
    """picture with colours from top to low over the height of r"""
    k = ((np.arange(shape[0]) - r[1]) / (r[3] - r[1])).clip(0, 1)[:, None, None]; return np.broadcast_to(np.array(top, float) * (1 - k) + np.array(low, float) * k, shape + (3,))


def label(P):
    a = P['#0']; paris = a[128, 3, 2] > a[128, 3, 0]; im = Image.fromarray(a); r = 46, 26, 200, 93          # the rim is dark red (Teito) or violet (Paris)
    p = a.astype(int); y, x = np.mgrid[:256, :256]; far = np.hypot(x - 127.5, y - 127.5); keep = (far > 122) | (far < 42) | (y > 87) & (x > 153) & ~((x > 176) & (x < 187) & (y < 92)) | (y > 84) & (x > 186)          # rim, hole, girl, TM: not a source of colour either
    ink = ((p[..., 2] < 225) if paris else (p[..., 0] < 236) | (p[..., 1] < 110)) & (x >= r[0]) & (x < r[2]) & (y >= r[1]) & (y < r[3]) & ~((x > 167) & (y < 56))
    ink = np.asarray(Image.fromarray(ink.astype('u1') * 255).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(3))) > 0; ink[84:92, 177:187] = ink[82:88, 160:187] = True; grey = (np.ptp(p[..., :3], -1) < 60) & (p[..., 0] < 225) & (x > 159) & (x < 187) & (y > 81) & (y < 91) & (not paris); ink |= grey; keep &= ~grey; edge = far > 116; fill(im, (0, 0, 256, 256), lambda q: ink | keep | edge | (p[..., :3].max(-1) < 215) | (y > 92), 0); im = Image.fromarray(np.where((ink & ~keep)[..., None], np.where(edge[..., None], a[:, ::-1], np.asarray(im)), a))          # the thin ring comes from the other side
    fill(im, (60, 193, 185, 211), (lambda p: (p[..., 2] > p[..., 0] + 24) & (p[..., 0] < 150)) if paris else (lambda p: (p[..., 0] - p[..., 1] > 90) & (p[..., 0] < 235)), 1); a[:] = np.asarray(im); s = a.shape[:2]
    sakura, wars = letters(s, (48, 26, 130, 62), 'Sakura', 37, f=K, bold=.5, rim=1, drop=False, cy=45), letters(s, (127, 26, 186, 62), 'Wars', 37, f=K, bold=.5, rim=1, drop=False, cy=45); online = letters(s, (86, 64, 184, 92), 'Online', 31, f=K, bold=.5, rim=1, drop=False, cy=77)
    line = Image.new('L', (s[1] * Z, s[0] * Z)); ImageDraw.Draw(line).line([(x * Z, y * Z) for x, y in ((49, 63), (81, 63), (83, 60), (86, 68), (88, 61), (90, 63), (188, 63))], 255, round(1.5 * Z)); line = np.asarray(line.resize(s[::-1], Image.BOX)) / 255
    over(a, grown(line, .8) * .7, (90, 84, 96)); over(a, line, (70, 190, 200) if paris else (246, 190, 40))
    for m in sakura, wars, online: over(a, grown(m, 1.2), (84, 74, 88))
    over(a, sakura, shade(s, (0, 32, 0, 58), (255, 90, 150), (206, 10, 50))); over(a, wars, shade(s, (0, 32, 0, 58), (92, 70, 210), (176, 110, 226))); over(a, online, shade(s, (0, 66, 0, 88), *(((190, 255, 220), (40, 180, 190)) if paris else ((255, 226, 190), (255, 130, 190)))))
    m = letters(s, (34, 193, 194, 211), '~ Elegant Days in Paris ~' if paris else '~ Long Days in the Imperial Capital ~', 14, f=S, bold=.15, rim=1); over(a, grown(m, 1.3) * .85, WHITE); over(a, m, (16, 40, 110) if paris else (180, 10, 50)); return paris


FILES_ = {'OOHIROMA': oohiroma, 'PE_WINDOW': window, 'SIN_GENKAN_LIST': genkan, 'SIN_MAP_LIST': maps, 'SIN_MAP_SPRITE': sprite, 'SOFTKEY': softkey, 'STAFF_ROLL': staff, 'ST_RESULT': result, 'SY_EFFECT': effect, 'SY_MAP': city, 'TETYOU': notebook, 'VM_SELECT': memory}


def pictures(read):
    out = {}
    for f, job in FILES_.items(): P = on_pics.Pics(f + '.PVM', read(f + '.PVM')); job(P.S); out[f + '.PVM'] = P.done()
    P = on_pics.Pics('0GDTEX.PVR', read('0GDTEX.PVR')); label(P.S); out['0GDTEX.PVR'] = P.done()
    out['TETYOU.CSB'] = moved(read('TETYOU.CSB'))
    return out


if __name__ == '__main__':
    import ex; from gdi import Gdi
    os.makedirs(ROOT + '/work/ons', exist_ok=True); g = Gdi(ex.disc('ont')); O = Gdi(ex.disc('onp'))
    if len(sys.argv) > 1: FILES_ = {k: v for k, v in FILES_.items() if k in sys.argv[1:]}
    sheets = [(n, g.read(n), d) for n, d in pictures(g.read).items()]; read = O.read; P = on_pics.Pics('0GDTEX.PVR', read('0GDTEX.PVR')); assert label(P.S) and not label(on_pics.Pics('0GDTEX.PVR', g.read('0GDTEX.PVR')).S); sheets.append(('0GDTEX_onp.PVR', read('0GDTEX.PVR'), P.done()))
    for n, old, d in sheets:
        if n.endswith('.CSB'): continue
        A, D = (on_pics.Pics(n, x).S for x in (old, d))
        for k in A:
            if (A[k] == D[k]).all(): continue
            assert len(old) == len(d), n
            z = 2 if A[k].shape[1] < 512 else 1; w, h = A[k].shape[1] * z, A[k].shape[0] * z; s = Image.new('RGB', (w * 2 + 8, h), (110, 150, 130))
            for i, a in enumerate((A[k], D[k])): im = Image.fromarray(a).resize((w, h), 0); s.paste(im, (i * (w + 8), 0), im)
            s.save('%s/work/ons/pvmo-%s-%s.png' % (ROOT, n[:-4], k[1:]))
