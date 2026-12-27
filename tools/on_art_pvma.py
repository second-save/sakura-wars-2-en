"""Sakura Wars Online: pictures of the PVM files B to G (before the game, telegram bar, bromides, cards, chat rooms, character, poker, scores, guide) and two window files whose pieces move.
pictures(read) -> {file name: new bytes}; CLI: check sheets work/ons/pvma-*.png (Japanese left, English right)
The .CSB file of the same name holds the rectangles: Ninja cell lists NJSP, 64 bytes per piece: texture, kind (shorts), centre x, y, w, h (floats), .., at +48 u, v, u2, v2. The boxes below lie inside them."""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import on_pics, sw1_gfx
from sw3_gfx import B, C, K, R, ROOT, S, dark, fill
Z = 4; WHITE, BLACK = (255, 255, 255), (0, 0, 0)


# --- drawing ----------------------------------------------------------------------------------------------------------------------
def put(im, t, box, size, ink, font=B, rim=None, rw=0, bold=0, align='c', step=None, skew=0, base=None, shadow=None, squeeze=None, turn=0, gap=0):
    """t (lines at \\n) in the box x0, y0, x1, y1, nothing goes over its edge; too wide lines are squeezed. ink = colour or picture; rim, rw = outline; bold = more weight; shadow = [(dx, dy, colour)]; gap = more room between letters"""
    x0, y0, x1, y1 = box; W, H = x1 - x0, y1 - y0; f = ImageFont.truetype(font, round(size * Z)); L = t.split('\n'); cap = -f.getbbox('H', anchor='ls')[1] / Z; step = step or size * 1.1; pad = rw + bold
    far = max(f.getlength(l) / Z + gap * (len(l) - 1) for l in L); q = squeeze or min(1, (W - 2 * pad - abs(skew) * cap) / far)
    if q < .72: print('narrow %.2f' % q, repr(t))
    if q * far + 2 * pad > W + 1: print('too wide', repr(t))
    M = Image.new('L', (W * Z, H * Z)), Image.new('L', (W * Z, H * Z))
    for i, l in enumerate(L):
        b = (base - y0 if base else (H + cap - step * (len(L) - 1)) / 2) + step * i; w = f.getlength(l) / Z + gap * (len(l) - 1); x = {'c': (W - w * q - skew * cap) / 2, 'l': pad, 'r': W - w * q - pad - skew * cap}[align]
        for m, s in zip(M, (bold, bold + rw)):
            n = Image.new('L', (round((w + 2 * size) * Z), H * Z)); D = ImageDraw.Draw(n); at = size * Z
            for c in l if gap else [l]: D.text((at, round(b * Z)), c, 255, font=f, anchor='ls', stroke_width=s * Z); at += f.getlength(c) + gap * Z
            # output -> input: x' = (x - x of the text + skew (y - baseline)) / q + margin
            m.paste(255, (0, 0), n.transform(m.size, Image.AFFINE, (1 / q, skew / q, (-x * Z - skew * b * Z) / q + size * Z, 0, 1, 0), Image.BICUBIC))
    if turn: M = [m.rotate(turn, Image.BICUBIC) for m in M]
    m, o = (m.resize((W, H), Image.LANCZOS).point(lambda v: 0 if v < 10 else v) for m in M)
    def lay(m, c, dx=0, dy=0):
        T = Image.new('RGBA', (W, H), c + (0,)) if isinstance(c, tuple) else c.convert('RGBA').crop((0, 0, W, H)); T.putalpha(m); k = im.crop(box); F = Image.new('RGBA', (W, H)); F.paste(T, (dx, dy)); k.alpha_composite(F); im.paste(k, box)
    for dx, dy, c in shadow or []: lay(o, c, dx, dy)
    if rim: lay(o, rim)
    lay(m, ink)


def wipe(im, box, c=None): im.paste((c or im.getpixel(box[:2])[:3]) + (0,), box)


def near(*C, d=60): return lambda a: np.min([np.abs(a - np.array(c)).max(-1) for c in C], 0) < d


def flat(im, box, hit, grow=1): fill(im, box, hit, grow)          # even ground


def quilt(im, box, hit, src, grow=1, n=9):
    """grounds with a pattern: the lettering (hit(rgb)) in the box is filled dot group by dot group with the best fitting piece of src that is free of it"""
    a = np.array(im); X0, Y0, X1, Y1 = src; p = a[Y0:Y1, X0:X1, :3].astype(float); m = np.zeros(p.shape[:2], bool); x0, y0, x1, y1 = box[0] - X0, box[1] - Y0, box[2] - X0, box[3] - Y0; m[y0:y1, x0:x1] = hit(p[y0:y1, x0:x1])
    for _ in range(grow): m |= np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    see = a[Y0:Y1, X0:X1, 3] > 0; m &= see; h = n // 2; V = np.lib.stride_tricks.sliding_window_view; ok = V(~m & see, (n, n)).all((2, 3)); assert ok.sum() > 20, (box, ok.sum()); P = V(p, (n, n), (0, 1)).transpose(0, 1, 3, 4, 2)[ok]
    todo = m.copy()
    while todo.any():
        k = V(np.pad(~todo & see, 2), (5, 5)).sum((2, 3)) * todo; y, x = np.unravel_index(k.argmax(), k.shape); y0, x0 = min(max(y - h, 0), p.shape[0] - n), min(max(x - h, 0), p.shape[1] - n); s = np.s_[y0:y0 + n, x0:x0 + n]
        w = (~todo[s] & see[s])[..., None]; e = (((P - p[s]) * w) ** 2).sum((1, 2, 3)); b = P[e.argmin()]; t = todo[s]; p[s][t] = b[t]; todo[s] = False
    a[Y0:Y1, X0:X1, :3][m] = p[m]; im.paste(Image.fromarray(a))


def copy(im, a, *to):
    p = im.crop(a)
    for x, y in to: im.paste(p, (x, y))


# --- before the game ----------------------------------------------------------------------------------------------------------------
def banner(im):
    """two halves of one line"""
    L = Image.new('RGBA', (256, 64)); [L.paste(im.crop((0, 64 * i, 128, 64 * i + 64)), (128 * i, 0)) for i in (0, 1)]; a = np.asarray(L)[..., :3].astype(int)
    quilt(L, (24, 7, 234, 58), lambda p: (p[..., 0] > p[..., 1] + 8) | (p.min(-1) < 105) | (p.sum(-1) < 550) & (abs(np.arange(210) - 102) < 86), (0, 0, 256, 64), 2); put(L, 'Tournament On!', (22, 6, 234, 60), 29, (238, 202, 110), rim=(180, 117, 82), rw=4, shadow=[(0, 1, (160, 100, 74))], bold=.3)
    for i in 0, 1: im.paste(L.crop((128 * i, 0, 128 * i + 128, 64)), (0, 64 * i))


def white(im, boxes, size=14):
    """white plates of the buttons: box, text"""
    for b, t in boxes: im.paste(WHITE + (255,), (b[0] - 1, b[1], b[2] + 1, b[3])); put(im, t, b, size, BLACK, C, bold=.25)


def buttons4(im): white(im, [((6, 181, 71, 203), 'Ready'), ((73, 181, 103, 203), 'Undo'), ((105, 181, 167, 203), 'Trade Card'), ((186, 181, 227, 203), 'Leave')], 15)
def buttons3(im): white(im, [((145, 229, 207, 251), 'Room Setup')], 14)
def buttons7(im): white(im, [((1, 68, 31, 92), 'Stop'), ((33, 68, 63, 92), 'Start'), ((1, 100, 47, 124), 'Rematch'), ((49, 100, 79, 124), 'Trade')], 14)


CREAM = [(1, 1, (238, 255, 204))]


def words6(im):
    for y, t in (136, 'Profile'), (160, 'Message'), (184, 'E-mail'): wipe(im, (0, y, 104, y + 24)); put(im, t, (2, y, 104, y + 24), 18, (34, 0, 68), shadow=CREAM + [(1, 0, CREAM[0][2])])
    wipe(im, (104, 136, 168, 160)); put(im, 'Record', (105, 136, 168, 160), 18, (34, 0, 68), shadow=CREAM + [(1, 0, CREAM[0][2])])
    wipe(im, (112, 160, 256, 208)); wipe(im, (168, 136, 256, 160)); wipe(im, (104, 184, 168, 208)); wipe(im, (160, 208, 256, 232)); k = dict(font=R, bold=.2, shadow=[(1, 1, (34, 204, 204))])
    for b, t in ((112, 160, 139, 184), 'Yes'), ((104, 184, 168, 208), 'No'), ((168, 136, 249, 160), 'Wait'), ((168, 160, 256, 184), 'Start Trade'), ((168, 184, 248, 208), 'Stop Trade'), ((208, 208, 253, 232), 'Back'), ((160, 208, 206, 232), 'OK'): put(im, t, b, 16 if t != 'Yes' else 15, WHITE, **k)
    red = dict(font=R, bold=.1)
    for b, t in ((0, 208, 80, 232), 'Time Limit'), ((80, 208, 104, 232), 'Mon'), ((0, 232, 40, 256), 'None'), ((40, 232, 64, 256), 'x'), ((64, 232, 88, 256), 'sec'): wipe(im, b); put(im, t, b, {'x': 18, 'Mon': 12, 'sec': 14}.get(t, 16), (255, 0, 0), **red)


def words8(im):
    wipe(im, (0, 0, 128, 128)); k = dict(font=R, bold=.2, shadow=[(1, 1, (34, 102, 119))])
    for b, t in ((0, 0, 56, 24), 'Yes'), ((56, 0, 104, 24), 'OK'), ((0, 24, 64, 48), 'No'), ((64, 24, 112, 48), 'Back'), ((0, 48, 80, 72), 'Start Trade'), ((0, 72, 80, 96), 'Stop Trade'), ((0, 96, 80, 120), 'Wait'): put(im, t, b, 16, (187, 187, 187), **k)


def pills(L, blank, ink, w=88, h=24, x=(0, 128), size=16, up=0):
    """two columns of buttons: every one gets the empty button of the same picture under its new text"""
    def op(im):
        e = im.crop((blank[0], blank[1], blank[0] + w, blank[1] + h))
        for x0, C_ in zip(x, L):
            for i, t in enumerate(C_):
                if t: im.paste(e, (x0, 24 * i)); put(im, t, (x0 + 5, 24 * i, x0 + w - 5, 24 * i + h - up), size, ink, C, bold=.3)
    return op


RULES1 = ('Viewing: Add', 'Viewing: Solo', '15 Mon', '30 Mon', '60 Mon', 'Overtime', 'Show Cards'), ('East & South', 'Open Tanyao', 'Red Fives', 'Wareme', 'Specials', 'Variable', 'Tournament', '5 Mon', 'Original', 'East Only')
RULES2 = ('Revolution', 'Sequence', '6 Matches', '3 Matches', 'Fall', 'Card Swap', '8-Stop', 'Jo-Killer', 'Stepping Stone'), ('Joker', 'Open Cards', 'Max 10 Cards', 'Max 20 Cards', '', '2 Changes', '1 Change', '1 Match', '4 Matches', '8 Matches')
RULES3 = ('Viewing', 'Overtime', 'Show Cards', 'East & South', 'Open Tanyao', 'Red Fives', 'Wareme', 'Specials', 'Revolution', 'Sequence'), ('Fall', 'Card Swap', '8-Stop', 'Jo-Killer', 'Stepping Stone', 'Joker', 'Open Cards', 'Chip Loan', 'No Changes')
PLANS = ('Basic', 'Fast', 'Expert', 'Easy', 'Local', 'Full Rules', 'Original', 'Normal', 'Jackpot', 'Free'), ('Matches', 'Starting Mon', 'Time Limit')
VIOLET = (17, 0, 51)


def old16(im):
    """no window file shows these words"""
    k = 85, 17, 0
    for b, t in ((0, 0, 51, 21), 'Rematch'), ((52, 0, 106, 21), 'Leave'), ((0, 21, 76, 41), 'Undo'), ((0, 41, 76, 61), 'Ready'), ((0, 61, 76, 81), 'Rules'), ((0, 81, 76, 102), 'Trade Card'), ((0, 236, 76, 256), 'See Rules'): wipe(im, b, k); put(im, t, b, 14, k, B)
    im.paste((238, 238, 170, 255), (132, 51, 146, 68)); put(im, 'Left', (131, 52, 147, 69), 12, k, C, bold=.3)
    im.paste((238, 238, 170, 255), (134, 116, 164, 131)); put(im, 'Sign', (132, 113, 164, 134), 15, k)


# --- windows, telegram bar, bromides, cards -----------------------------------------------------------------------------------------
def yesno(y0):
    """both plates of a row are the same and even on all sides: the brightest of the eight dots is free of ink"""
    def op(im):
        a = np.array(im)
        for y in y0, y0 + 24:
            two = np.stack([a[y + 3:y + 21, x + 4:x + 60] for x in (0, 64)]); V = np.concatenate([two, two[:, ::-1], two[:, :, ::-1], two[:, ::-1, ::-1]]); V = np.take_along_axis(V, V[..., :3].astype(int).sum(-1).argmax(0)[None, ..., None], 0)[0]
            for x in 0, 64: a[y + 3:y + 21, x + 4:x + 60] = V
        im.paste(Image.fromarray(a))
        for i in 0, 1:
            for j, t in enumerate(('Yes', 'No')): put(im, t, (64 * j + 5, y0 + 24 * i + 4, 64 * j + 59, y0 + 24 * i + 20), 17, (16, 16, 8), S, bold=.4)
    return op


def signs(im):
    """little plates that turn: front, then seen from the side"""
    for n, (x, y) in enumerate(((64, 0), (96, 0), (64, 32), (96, 32), (64, 64), (96, 64))):
        a = np.array(im); p = a[y:y + 32, x:x + 32]; ink = (np.abs(p[..., :3].astype(int) - (238, 98, 0)).max(-1) > 30) & (p[..., 3] > 0); w = np.zeros((32, 32), bool); face = {0: (4, 6, 27, 26), 1: (5, 6, 28, 26), 2: (12, 8, 22, 26), 3: (12, 8, 22, 26), 4: (10, 8, 20, 26), 5: (10, 8, 20, 26)}[n]
        w[face[1]:face[3], face[0]:face[2]] = True; p[ink & w] = (238, 98, 0, 255); im.paste(Image.fromarray(a))
        put(im, 'Sign', (x + face[0] - 1, y + 5, x + face[2] + 1, y + 27), 15 if n < 2 else 14, (115, 49, 0), C, bold=.15, squeeze=.86 if n < 2 else .45)


def lamp(im, box, ground, ink, dy=0):
    im.paste(ground + (255,), box); put(im, 'TEL', box, 16, ink, C, bold=.5)


def trade(im):
    for x, ink, hit in (0, (102, 68, 0), lambda a: a.max(-1) < 215), (88, (51, 34, 0), lambda a: a.max(-1) < 100):
        for y, t in (0, 'Trade OK'), (40, 'Cancel'): quilt(im, (x + 9, y + 9, x + 78, y + 31), hit, (x + 8, y + 8, x + 80, y + 32), 1, 5); put(im, t, (x + 9, y + 8, x + 79, y + 32), 17, ink, S, bold=.4)


def counts(im):
    k = 85, 34, 0; wipe(im, (80, 0, 96, 16)); put(im, 'pcs', (80, 0, 97, 16), 13, k, C, bold=.35); wipe(im, (104, 0, 120, 16)); put(im, 'types', (56, 32, 92, 48), 13, k, C, bold=.35, align='l')          # window file: TYPES


def menu(im): im.paste((255, 238, 187, 255), (29, 39, 97, 57)); put(im, 'Menu', (28, 34, 98, 62), 20, (119, 51, 0), S, bold=.4)


def opens(im):
    for i, t in enumerate(('Open', 'End Trade')):
        for y, ink, g in (64 * i, (119, 51, 0), (255, 238, 187)), (64 * i + 32, (51, 34, 0), (136, 136, 102)): im.paste(g + (255,), (16, y + 7, 90, y + 27)); put(im, t, (14, y + 2, 91, y + 30), 19, ink, S, bold=.4)


KAI = {8: 199, 25: 203}
BOX = {12: (204, 88, 224, 108), 14: (203, 90, 224, 108), 15: (207, 90, 222, 106), 16: (202, 87, 223, 108), 19: (204, 89, 224, 108), 20: (204, 91, 220, 106), 21: (204, 90, 222, 108), 23: (210, 92, 228, 109), 24: (204, 90, 220, 106)}          # 22 is drawn as a chip of the circuit board


def times(n):
    """かい = "times" behind a number, 回 (a square seal) = x"""
    def op(im):
        a = np.array(im)[..., :3].astype(int)
        if n in BOX:
            b = BOX[n]; p = a[b[1]:b[3], b[0]:b[2]]; g = np.concatenate([p[0], p[-1]]); light = n in (20, 23); s = p.reshape(-1, 3); ink = tuple(int(v) for v in s[s.sum(1).argmax() if light else s.sum(1).argmin()]); allr = lambda q: np.ones(q.shape[:2], bool)
            if n in (15, 19, 21, 23): im.paste(tuple(int(v) for v in np.median(g, 0)) + (255,), b)
            else: quilt(im, b, allr, (b[0] - (40 if n != 20 else 4), b[1] - (24 if n != 20 else 50), b[2] + (7 if n != 14 else 4), min(b[3] + 14, 118)), 0, 7)
            put(im, 'x', b, 19, ink, B); return
        x = KAI.get(n, 201); b = x, 91 if n != 25 else 89, 229, 109; p = a[b[1]:b[3], b[0]:b[2]].reshape(-1, 3); ink = tuple(int(v) for v in p[p.sum(1).argmin()]); ink = (74, 24, 0) if n == 9 else ink; far = {2: 90, 7: 60, 17: 120, 10: 130}.get(n, 75)
        hit = lambda q: (np.abs(q - ink).max(-1) < far) | (q.sum(-1) < sum(ink) + (170 if n in (3, 4, 5, 6, 8, 11, 13, 25) else 110)); hit = {10: lambda q: q[..., 2] < 200, 17: lambda q: q[..., 1] < 150, 18: lambda q: q.max(-1) < 185, 9: lambda q: q.max(-1) < 175}.get(n, hit)
        right = {9: 222, 2: 226, 10: 224, 18: 225, 17: 224}.get(n, 228); quilt(im, (x, b[1], right, 104 if n == 9 else b[3]), hit, (160, 84, 230, 116), 1, 7)
        put(im, 'times', (x, 88, right, 110), 14.7, ink, C, bold=.2)
    return op


def licence(im):
    """driving licence parody"""
    paper, grey = (255, 255, 246), (150, 150, 146)
    im.paste(paper + (255,), (2, 28, 12, 100)); L = Image.new('RGBA', (76, 11), paper + (255,)); put(L, 'ONSEN CARD', (0, 0, 76, 11), 12, (98, 164, 226), C, bold=.2, gap=.8); im.paste(L.rotate(90, expand=True), (1, 27))
    for b, t, z in ((213, 6, 230, 25), '', 9), ((112, 88, 127, 96), 'TYPE', 8), ((106, 100, 119, 107), 'etc', 8), ((106, 110, 119, 118), '2nd', 8), ((122, 108, 230, 118), '', 9), ((36, 141, 208, 149), '', 8): im.paste(paper + (255,), b); t and put(im, t, b, z, grey, C)
    put(im, 'Issued', (197, 9, 231, 22), 11, grey, C); put(im, 'Card terms etc.', (122, 107, 180, 119), 10, grey, C, align='l'); put(im, "I'm the best!", (180, 107, 229, 119), 10, grey, C, align='r')
    put(im, 'Guruguru Onsen Certified Member   Class 1 Ordinary Onsen Card', (36, 139, 209, 150), 8, grey, C)
    copy(im, (8, 6, 12, 70), (0, 154)); copy(im, (8, 70, 12, 116), (100, 154))


# --- chat rooms ---------------------------------------------------------------------------------------------------------------------
def think(im):
    """one letter per piece"""
    wipe(im, (0, 256, 400, 336), (68, 17, 0))
    for i, c in enumerate('Think'): put(im, c, (80 * i, 256, 80 * i + 80, 336), 66, (255, 204, 0), rim=(68, 17, 0), rw=5, bold=1.5, base=318, turn=(5, -4, 3, -5, 4)[i])


def commercial(im): wipe(im, (5, 39, 122, 81), (255, 82, 246)); put(im, 'Ad Break', (5, 39, 122, 81), 28, WHITE, rim=(255, 82, 246), rw=2.2, bold=1); hard(im)


def hard(im): a = np.array(im); a[..., 3] = np.where(a[..., 3] > 120, 255, 0); im.paste(Image.fromarray(a))


def timetable(im): im.paste(WHITE + (255,), (0, 85, 36, 100)); put(im, 'Classes', (0, 85, 37, 101), 13, (32, 36, 32), C, bold=.2)


def found(im): b = 72, 13, 115, 27; flat(im, b, lambda a: a.sum(-1) < 560, 1); put(im, 'Lost Items', (73, 12, 115, 28), 11.5, (82, 65, 24), C, bold=.2)


def board(im):
    wipe(im, (33, 33, 256, 127), WHITE); put(im, '/', (110, 33, 128, 53), 19, WHITE, R); put(im, 'On duty:', (52, 52, 120, 74), 18, WHITE, R, align='l'); put(im, "Let's have a talk", (44, 90, 226, 116), 22, WHITE, R)


def boom(L):
    """beat of the loudspeakers in cut-out letters: letter, centre, size, turn"""
    def op(im):
        im.paste(BLACK + (0,), (0, 0, 256, 256)); f = lambda z: ImageFont.truetype(B, z * Z); o, m = Image.new('L', (256 * Z, 256 * Z)), Image.new('L', (256 * Z, 256 * Z))
        for c, x, y, z, turn in L:
            for k, w in (o, .13), (m, .035): n = Image.new('L', k.size); ImageDraw.Draw(n).text((x * Z, y * Z), c, 255, font=f(z), anchor='mm', stroke_width=round(z * w * Z)); k.paste(255, (0, 0), n.rotate(turn, Image.BICUBIC, center=(x * Z, y * Z)))
        o, m = (np.asarray(k.resize((256, 256), Image.LANCZOS)) for k in (o, m)); a = np.zeros((256, 256, 4), np.uint8); a[..., :3] = m[..., None]; a[..., 3] = np.where(o > 120, 255, 0); a[a[..., 3] == 0] = 0; im.paste(Image.fromarray(a))
    return op


# --- character, poker, scores, guide --------------------------------------------------------------------------------------------------
def player(im):
    k = 68, 17, 0; wipe(im, (0, 0, 96, 72), k); wipe(im, (104, 17, 128, 72), k); wipe(im, (0, 72, 128, 120), k)
    for b, t, al in ((2, 0, 64, 24), 'Name', 'l'), ((0, 24, 71, 48), 'Birth', 'r'), ((73, 24, 96, 48), 'Year', 'l'), ((73, 0, 96, 24), 'Mo.', 'l'), ((77, 48, 96, 72), 'Day', 'l'), ((104, 24, 128, 48), 'Yr', 'c'), ((104, 48, 128, 72), 'Mo.', 'c'), ((2, 48, 64, 72), 'Sex', 'l'): put(im, t, b, 16, k, C, bold=.55, align=al)
    put(im, 'Player Info', (0, 72, 128, 96), 19, k); put(im, 'Profile', (0, 96, 112, 120), 19, k)


HANDS = ((0, 0, 128, 72), 'Five of\na Kind'), ((0, 72, 128, 144), 'Royal\nStraight\nFlush'), ((0, 144, 128, 216), 'Straight\nFlush'), ((0, 216, 128, 248), 'Four of a Kind'), *(((128, 32 * i, 256, 32 * i + 32), t) for i, t in enumerate(('Full House', 'Flush', 'Straight', 'Three of a Kind', 'Two Pair', 'One Pair', 'No Pair')))


def hands(im):
    gold = Image.new('RGB', (128, 72), (255, 251, 204))
    for b, t in HANDS: wipe(im, b, (187, 153, 119)); n = t.count('\n'); put(im, t, (b[0] + 8, b[1], b[2] - 8, b[3]), (22, 25, 21)[n], gold, S, bold=.35, rim=(187, 119, 51), rw=1, step=(0, 27, 21)[n], shadow=[(1, 1, (51, 34, 17))])


def bets(im):
    k = 51, 17, 0; wipe(im, (0, 0, 128, 60), k); wipe(im, (0, 60, 128, 100), k); wipe(im, (128, 64, 136, 100), k); wipe(im, (136, 80, 176, 100), k)
    for b, t in ((0, 0, 64, 20), 'Check'), ((64, 0, 128, 20), 'Call'), ((0, 20, 64, 40), 'Raise'), ((64, 20, 128, 40), 'Bet'), ((0, 40, 88, 60), 'Fold'), ((0, 60, 88, 80), 'Cancel'), ((88, 60, 136, 80), 'Pass'): put(im, t, b, 18, k, S, bold=.4)
    put(im, 'Changes Left:', (4, 80, 132, 100), 18, k, S, bold=.4, align='r')


def match(im):
    brown, k = (204, 170, 136, 255), (85, 34, 0)
    im.paste(brown, (7, 4, 23, 20)); im.paste(brown, (48, 4, 80, 20)); put(im, 'Rd.', (5, 2, 23, 22), 13, k, S, bold=.3)
    for x, y, t in (6, 66, 'Bet'), (70, 66, 'Change'), (6, 90, 'Throw'): im.paste(brown, (x + 1, y + 2, x + 50, y + 18)); put(im, t, (x, y, x + 53, y + 20), 16, k, S, bold=.3)


def folded(im):
    for y, t, c in (24, 'Fold', (51, 34, 136)), (48, 'Pass', (34, 136, 68)): wipe(im, (0, y, 88, y + 24), (136, 68, 51)); put(im, t, (0, y, 88, y + 24), 20, c, S, bold=.4)


def calls(L, ink):
    def op(im):
        for i, t in enumerate(L):
            y = 80 * i; a = np.array(im); p = a[y + 16:y + 64, 40:216, :3].astype(int); white_ = p.min(-1) > 205; m = np.zeros((256, 256), bool)
            m[y + 16:y + 64, 40:216] = white_ | (np.abs(p - ink).max(-1) < 90); g = p[~m[y + 16:y + 64, 40:216]]; mid = np.median(g, 0); far = np.abs(p - mid).max(-1)
            yy, xx = np.mgrid[0:256, 0:256]; cy = y + 39.5; inside = ((xx > 64) & (xx < 191) & (abs(yy - cy) < 23.5)) | (np.hypot(xx - 64, yy - cy) < 23) | (np.hypot(xx - 191, yy - cy) < 23); m &= inside; sure = m.copy()
            for tone in range(20, 48, 3):          # white rim, its glow and shadow: everything too far from the ground, as long as enough of the ground is left to copy from
                m = sure.copy(); m[y + 16:y + 64, 40:216] |= far > tone; m &= inside; free = inside & ~m
                free &= np.roll(free, 1, 0) & np.roll(free, -1, 0) & np.roll(free, 1, 1) & np.roll(free, -1, 1)
                if (np.lib.stride_tricks.sliding_window_view(free, (5, 5)).all((2, 3))).sum() > 60: break
            for d in range(64): a[y + 8 + d, 64:192] = np.median(a[y + 8 + d, 64:192], 0) if d < 9 or d > 54 else a[y + 8 + d, 64:192]
            ring = (np.hypot(np.minimum(xx, 255 - xx) - 64, yy - cy) > 22.5) & (np.hypot(np.minimum(xx, 255 - xx) - 64, yy - cy) < 31) & ((xx < 64) | (xx > 191)) & (abs(yy - cy) < 40); a[ring] = a[y + np.minimum(yy - y, 79 - yy + y), np.minimum(xx, 255 - xx)][ring]          # frame: straight rows, corners like the clean one at the top left
            hide = Image.fromarray(a); h = np.array(hide); h[~inside, 3] = 0; hide.paste(Image.fromarray(h)); box = 40, y + 15, 216, y + 64; quilt(hide, box, lambda q, m=m[y + 15:y + 64, 40:216]: m, box, 1, 5)
            h = np.array(hide); a[inside, :3] = h[inside, :3]; im.paste(Image.fromarray(a)); put(im, t, (34, y + 10, 222, y + 70), 52, ink, S, rim=WHITE, rw=2.6, bold=.7, skew=.22, shadow=[(1, 1, tuple(int(v * .8) for v in mid))])
    return op


def ante(im): flat(im, (28, 44, 231, 104), lambda a: a[..., 0] < 232, 2); put(im, 'You cannot pay the ante.\nThe game will end.', (24, 36, 232, 110), 19, (136, 68, 51), S, bold=.35, step=34)


def scores(im):
    for b, t in ((34, 78, 106, 94), 'Name'), ((78, 142, 126, 158), 'Total'): im.paste((255, 187, 68, 255), (b[0], b[1] - 3, b[2], b[3] + 3)); im.paste((255, 238, 170, 255), b); put(im, t, (b[0] - 2, b[1] - 3, b[2] + 2, b[3] + 3), 16, (102, 51, 17))


def guide1(im):
    paper, k = (255, 255, 238, 255), (68, 17, 0)
    im.paste(paper, (55, 7, 151, 26)); put(im, 'Tournament Info', (47, 5, 163, 27), 18, (255, 0, 0), C, bold=.4)
    im.paste(paper, (74, 33, 137, 55)); put(im, 'Mahjong', (74, 31, 142, 57), 17, k)
    for y, t in (96, 'Poker'), (120, 'Daifugo'), (144, 'Koi-koi'):
        flat(im, (89, y, 186, y + 24), lambda a: ~((a[..., 0] > 200) & (a[..., 1] - a[..., 2] > 20) & (a[..., 1] < 215)) & (a.max(-1) < 215), 1); put(im, t, (92, y, 186, y + 24), 17, k)
    for x, y in (212, 97), (208, 129): quilt(im, (208, y - 1, 248, y + 22), lambda a: a.max(-1) < 212, (208, y - 1, 248, y + 23), 1, 5)
    L = Image.new('RGBA', (80, 24)); L.paste(im.crop((208, 96, 248, 120)), (0, 0)); L.paste(im.crop((208, 128, 248, 152)), (40, 0)); put(L, 'Take Part', (4, 0, 76, 24), 17, BLACK, C, bold=.2); im.paste(L.crop((0, 0, 40, 24)), (208, 96)); im.paste(L.crop((40, 0, 80, 24)), (208, 128))


def guide0(im, one):
    im.paste(one.crop((72, 96, 200, 168)).rotate(-90, expand=True), (184, 0))          # the same names, lying
    for b, t in ((177, 210, 256, 231), 'Register'), ((193, 234, 256, 255), 'Cancel'): quilt(im, b, lambda a: a.max(-1) < 212, (b[0], b[1] - 1, 256, b[3]), 1, 5); put(im, t, b, 17, BLACK, C, bold=.2)


def guide2(im):
    g = 153, 136, 119, 255; im.paste(g, (96, 8, 113, 26)); put(im, 'on', (95, 6, 114, 26), 15, BLACK, C, bold=.3)
    for y, c, s in (80, (102, 85, 102), [(1, 1, (221, 221, 204))]), (104, (119, 255, 255), [(1, 1, (17, 17, 17))]): im.paste(g, (1, y + 2, 78, y + 22)); put(im, 'Enter Rank', (1, y, 79, y + 24), 17, c, C, bold=.5, shadow=s)


def guide6(im):
    k = 68, 34, 34; g = 187, 153, 85
    wipe(im, (0, 60, 128, 104), g); wipe(im, (0, 104, 84, 128), g); put(im, 'Will you go in', (6, 60, 127, 80), 18, k, S, bold=.3, align='r')
    L = Image.new('RGBA', (204, 24), g + (0,)); put(L, 'Talk Show Info', (0, 0, 204, 24), 23, k, S, bold=.3); im.paste(L.crop((0, 0, 124, 24)), (0, 80)); im.paste(L.crop((124, 0, 204, 24)), (4, 104))          # on the screen the second piece starts at 120


def effects(im):
    for y, c in (36, (85, 17, 0)), (100, (187, 0, 34)), (164, (0, 0, 187)), (228, (0, 85, 34)):
        wipe(im, (4, y, 92, y + 24), WHITE)
        for b, t, z in ((4, y, 44, y + 24), 'Left', 16), ((44, y, 68, y + 24), 'cards', 14), ((68, y, 92, y + 24), 'pts', 15): put(im, t, b, z, c, C if t != 'Left' else B, rim=WHITE, rw=1.6 if t != 'cards' else 1.3, bold={'Left': .1, 'cards': .15}.get(t, .45))


ART = {
    'BEFOREGAME': {1: banner, 3: buttons3, 4: buttons4, 6: words6, 7: buttons7, 8: words8, 9: pills(RULES1, (0, 168), WHITE), 10: pills(RULES2, (128, 96), WHITE), 11: pills(RULES3, (128, 216), VIOLET), 12: pills(PLANS, (128, 72), BLACK, 112, 20, size=17),
                   14: pills((('Revolution', 'Sequence'),), (0, 48), VIOLET), 16: old16},
    'BROADCAST': {1: lambda im: lamp(im, (39, 102, 71, 123), (49, 41, 32), (123, 49, 8)), 5: lambda im: [signs(im), lamp(im, (2, 5, 30, 28), (57, 45, 41), (255, 139, 24)), lamp(im, (2, 37, 30, 60), (57, 45, 41), (255, 196, 74))]},
    'BROMIDE_D': {1: trade, 3: counts, 4: menu, 6: opens},
    'CARD_BG': {n: times(n) for n in range(27) if n != 22},
    'D_WINDOW': {n: yesno(0) for n in range(3)},
    'EC_CELL_05': {8: think}, 'EC_CELL_14': {13: commercial}, 'EC_CELL_16': {4: timetable, 8: found, 23: board},
    'EC_CELL_17': {0: boom((('B', 52, 26, 48, 12), ('O', 94, 48, 48, -10), ('O', 44, 74, 48, 8), ('M', 84, 100, 50, -14), ('B', 170, 66, 62, 10), ('O', 216, 98, 62, -12), ('O', 170, 134, 62, 8), ('M', 210, 172, 62, -14))), 1: boom((('B', 88, 58, 86, 10), ('O', 150, 94, 86, -12), ('O', 88, 146, 86, 8), ('M', 142, 196, 84, -14)))},
    'EDITCHARA': {2: player}, 'GAME_EFFECT_NUMBER': {1: effects},
    'GAME_POKER': {0: hands, 2: bets, 5: match, 6: folded, 12: calls(('Raise!', 'Bet!'), (131, 56, 115)), 13: calls(('Check', 'Call'), (131, 72, 57)), 14: ante},
    'GAME_SCORE': {0: scores}, 'GUIDE': {1: guide1, 2: guide2, 6: guide6, 7: yesno(80)},
}


# --- window files ---------------------------------------------------------------------------------------------------------------------
# (cell list, texture, old u v u2 v2 in dots, size of the texture) -> x, y, w, h on the screen (top left; one number = so many dots to the right) and new u v u2 v2; None = as it was
EMPTY = 176, 176, 184, 208
MOVES = {
    'BEFOREGAME': [(14, 'g0_gba00', EMPTY, 256, (56, 0, 16, 32), None), (14, 'g0_gba00', (40, 176, 72, 208), 256, (8, 0, 16, 32), EMPTY), (14, 'g0_gba00', (72, 176, 104, 208), 256, (24, 0, 32, 32), None),          # "Undo" in the middle of its button
                   (31, 'g0_gba02', (208, 208, 234, 232), 256, (33.5, 0, 45, 24), (208, 208, 253, 232)), (31, 'g0_gba02', (232, 208, 253, 232), 256, (33.5, 0, 8, 8), (104, 168, 112, 176)),          # "Back", "OK": one piece instead of two with a gap
                   (32, 'g0_gba02', (160, 208, 184, 232), 256, (33, 0, 46, 24), (160, 208, 206, 232)), (32, 'g0_gba02', (183, 208, 205, 232), 256, (33, 0, 8, 8), (104, 168, 112, 176)),
                   (26, 'g0_gba02', (112, 160, 139, 184), 256, (42.5, 0, 27, 24), None)],
    'BROMIDE_D': [(6, None, (104, 0, 120, 16), 128, (52, 264, 36, 16), (56, 32, 92, 48))],
    'EDITCHARA': [(g, None, (0, 24, 96 if g == 35 else 72, 48), 128, -32, None) for g in (35, 36, 37)] + [(36, None, (72, 0, 96, 24), 128, -32, None), (37, None, (72, 48, 96, 72), 128, -36, None)],
}


def moved(d, L):
    d = bytearray(d); P = [m.start() + 8 for m in re.finditer(b'NJSP', d)]
    for g, _, old, z, at, new in L:
        o, n = struct.unpack_from('<2I', d, P[g]); hit = [e for e in range(P[g] + o, P[g] + o + 64 * n, 64) if all(abs(a * z - b) < .6 for a, b in zip(struct.unpack_from('<4f', d, e + 48), old))]; assert len(hit) == 1, (g, old, hit)
        if isinstance(at, int): struct.pack_into('<f', d, hit[0] + 4, struct.unpack_from('<f', d, hit[0] + 4)[0] + at)
        else: x, y, w, h = at; struct.pack_into('<4f', d, hit[0] + 4, x + w / 2, y + h / 2, w, h)
        if new: struct.pack_into('<4f', d, hit[0] + 48, *(v / z for v in new))
    return bytes(d)


def pictures(read):
    out = {}
    for f, A in ART.items():
        P = on_pics.Pics(f + '.PVM', read(f + '.PVM')); ims = {}
        for n, op in A.items():
            im = Image.fromarray(P.S['#%d' % n]).copy()
            if (f, n) == ('CARD_BG', 19): licence(im)
            op(im); ims[n] = im
        if f == 'GUIDE': ims[0] = Image.fromarray(P.S['#0']).copy(); guide0(ims[0], ims[1])
        for n, im in ims.items(): P.S['#%d' % n][:] = np.asarray(im)
        out[f + '.PVM'] = P.done()
    for f, L in MOVES.items(): out[f + '.CSB'] = moved(read(f + '.CSB'), L)
    return out


if __name__ == '__main__':
    import ex; from gdi import Gdi
    g = Gdi(ex.disc('ont')); os.makedirs(ROOT + '/work/ons', exist_ok=True)
    for f, d in pictures(g.read).items():
        if f.endswith('CSB'): continue
        old, new = on_pics.Pics(f, g.read(f)).S, on_pics.Pics(f, d).S; s = Image.new('RGB', (1500, 9000), (90, 130, 110)); x = y = r = 0
        for k in new:
            if np.array_equal(old[k], new[k]): continue
            a, b = (Image.fromarray(v[k]) for v in (old, new)); z = 2 if a.width < 256 else 1; w = 2 * a.width * z + 8
            if x + w > 1500: x = 0; y += r + 8; r = 0
            for i, v in enumerate((a, b)): v = v.resize((v.width * z, v.height * z), 0); s.paste(v, (x + i * (v.width + 4), y), v)
            x += w + 12; r = max(r, a.height * z)
        s.crop((0, 0, 1500, y + r)).save('%s/work/ons/pvma-%s.png' % (ROOT, f[:-4]))
