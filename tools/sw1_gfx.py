"""Redraws the text images of Sakura 1 in English. patch(name, bytes) -> bytes for any SPR file named in T, else unchanged.
CLI: sw1_gfx.py OUT.png WIDTH [NAME..] renders the English images of the named files (default all) on a sheet."""
import collections, os, sys
from PIL import ImageOps, Image, ImageChops, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sw1_spr
F = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts/')
R, B, S, K, C = (F + n + '.ttf' for n in ('MPLUSRounded1c-Medium', 'MPLUSRounded1c-ExtraBold', 'DMSerifDisplay-Regular',
                                        'KaushanScript-Regular', 'AsapCondensed-Medium'))
Q = 4       # supersampling
BLACK, WHITE = (0, 0, 0), (255, 255, 255)


def lines(txt, font, sz, sw, lead):
    f = ImageFont.truetype(font, sz * Q); L = txt.split('\n')
    return f, L, max(f.getlength(l) for l in L) / Q + 2 * sw, sz * lead * len(L)


def text(im, rect, txt, fill, stroke=None, sw=0, font=R, align='c', maxs=99, lead=1.12, rot=0, hard=None, valign='m', size=None):
    """Largest size that fits rect; fill = colour or [top colour, bottom colour]. hard = no blending with the key colour behind."""
    x0, y0, x1, y1 = rect; w, h = x1 - x0, y1 - y0
    if rot:
        w, h = h, w
    sz = size or next(z for z in range(maxs, 5, -1) if lines(txt, font, z, sw, lead)[2] <= w and lines(txt, font, z, sw, lead)[3] <= h + z * .15)
    f, L, tw, _ = lines(txt, font, sz, sw, lead)
    m, o = Image.new('L', (w * Q, h * Q)), Image.new('L', (w * Q, h * Q))
    cap = f.getbbox('H', anchor='ls'); ch = -cap[1]; step = sz * lead * Q
    top = ((h * Q - ch - step * (len(L) - 1)) / 2 if valign == 'm' else 4 * Q) + ch
    for k, l in enumerate(L):
        lw = f.getlength(l)
        x = {'c': (w * Q - lw) / 2, 'l': sw * Q, 'r': w * Q - lw - sw * Q}[align]
        ImageDraw.Draw(m).text((x, top + k * step), l, 255, font=f, anchor='ls')
        if sw:
            ImageDraw.Draw(o).text((x, top + k * step), l, 255, font=f, anchor='ls', stroke_width=round(sw * Q))
    m, o = (i.resize((w, h), Image.LANCZOS) for i in (m, o))
    col = Image.new('RGB', (w, h), fill if isinstance(fill, tuple) else fill[0])
    if not isinstance(fill, tuple):
        d = ImageDraw.Draw(col)
        for y in range(h):
            d.line((0, y, w, y), tuple(int(a + (b - a) * y / max(1, h - 1)) for a, b in zip(*fill)))
    if stroke:
        base = Image.new('RGB', (w, h), stroke); base.paste(col, (0, 0), m); col, a = base, o
    else:
        a = m
    if rot:
        col, a = col.rotate(rot, expand=True), a.rotate(rot, expand=True)
    reg = im.crop(rect)
    if hard is None:
        key = reg.getpixel((0, 0)); hard = key[3] == 0 or key[:3] in ((0, 255, 255), (0, 254, 255), (255, 255, 0))
    if hard:
        a = a.point(lambda v: 255 if v > 110 else 0)
    col = col.convert('RGBA'); reg.paste(col, (0, 0), a); im.paste(reg, rect[:2])
    return sz


def mode(im, rect):
    return collections.Counter(im.crop(rect).get_flattened_data()).most_common(1)[0][0]


def blank(im, rect, c=None):
    im.paste(c or mode(im, rect), rect)


def inpaint(im, rect, hit, grow=3):
    """Fill the pixels where hit(rgb) is true (grown a little) from around them: coarse-to-fine diffusion."""
    import numpy as np
    x0, y0, x1, y1 = rect; P = 24
    box = (max(0, x0 - P), max(0, y0 - P), min(im.width, x1 + P), min(im.height, y1 + P))
    a = np.array(im.crop(box).convert('RGB')).astype(float)
    m = np.zeros(a.shape[:2], bool)
    ix, iy = x0 - box[0], y0 - box[1]
    sub = a[iy:iy + y1 - y0, ix:ix + x1 - x0]
    m[iy:iy + y1 - y0, ix:ix + x1 - x0] = hit(sub) if hit else True
    m = np.array(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.MaxFilter(grow * 2 + 1))) > 0 if grow else m
    out, know = a.copy(), (~m).astype(float)
    levels = [(a * know[..., None], know)]
    while min(levels[-1][1].shape) > 3:
        v, k = levels[-1]; h, w = k.shape; h2, w2 = h // 2 * 2, w // 2 * 2
        v2 = v[:h2, :w2].reshape(h2 // 2, 2, w2 // 2, 2, 3).sum((1, 3)); k2 = k[:h2, :w2].reshape(h2 // 2, 2, w2 // 2, 2).sum((1, 3))
        s = np.maximum(k2, 1); levels.append((v2 / s[..., None], np.minimum(k2, 1)))
    cur = levels[-1][0] + (1 - levels[-1][1][..., None]) * a[~m].mean(0)
    for v, k in levels[-2::-1]:
        h, w = k.shape
        up = np.stack([np.array(Image.fromarray(cur[..., c].astype('float32')).resize((w, h), Image.BILINEAR)) for c in range(3)], -1)
        cur = np.where(k[..., None] > 0, v / np.maximum(k, 1e-6)[..., None], up)
    out[m] = cur[m]
    im.paste(Image.fromarray(out.clip(0, 255).astype('uint8')).convert('RGBA'), box[:2])


def near(*cols, d=80):
    import numpy as np
    return lambda a: np.any([np.abs(a - np.array(c)).sum(-1) < d for c in cols], 0)


# --- operations -------------------------------------------------------------------------------------------------------------
def label(txt, rect=None, fill=BLACK, stroke=None, sw=0, bg='mode', pad=1, **k):
    def op(im):
        r = rect or (0, 0) + im.size
        if bg == 'mode':
            blank(im, r)
        elif bg == 'corner':
            blank(im, r, im.getpixel(r[:2]))
        elif bg:
            blank(im, r, bg)
        p = (r[0] + pad, r[1], r[2] - pad, r[3])
        text(im, p, txt, fill, stroke, sw, **k)
    return op


def over(txt, rect, hit, fill, stroke=None, sw=0, grow=2, clear=None, **k):
    def op(im):
        inpaint(im, clear or rect, hit, grow); text(im, rect, txt, fill, stroke, sw, hard=False, **k)
    return op


def many(*ops):
    def op(im):
        for o in ops:
            o(im)
    return op


PINK = (150, 112, 112)
wht = dict(fill=(215, 215, 215), stroke=(63, 63, 79), sw=1.3)
dim = dict(fill=(95, 95, 95), stroke=(63, 63, 63), sw=1.3)
card = lambda t, **k: label(t, fill=BLACK, stroke=(255, 236, 200), sw=1, **k)


def title(no, txt, fill, stroke, hit, box, sw=2.5, size=50, x=60, y=150):
    def op(im):
        cols = [fill] if isinstance(fill, tuple) else fill
        inpaint(im, box, lambda a: near(*cols, d=130)(a) | (a.min(-1) > 170) | (near((120, 60, 90), d=110)(a) if len(cols) > 1 else False)
                if hit is None else hit(a) | (a.min(-1) > 225), 4)
        text(im, (x, y - 10, 600, y + 34), 'Episode %s' % no, fill, stroke, sw, S, 'l', 38, hard=False)
        text(im, (x, y + 40, 620, y + 40 + 62 * (txt.count('\n') + 1)), txt, fill, stroke, sw, S, 'l', size, hard=False)
    return op


T = {}


def add(name, i, op):
    T.setdefault(name.upper(), {})[i] = op


# system screens
add('WINDOW_A', 0, many(*[label(t, (x, 27, x + 40, 57), bg=(24, 24, 60, 255), fill=(247, 140, 66), font=C, maxs=20, pad=1) for t, x in (('TIME', 199), ('LIMIT', 304))]))


def loading(im, y=24):
    blank(im, (272, y, 367, y + 401), (0, 0, 0, 255))
    t = Image.new('RGBA', (400, 94), (0, 0, 0, 255)); text(t, (0, 0, 400, 94), 'Now Loading', WHITE, None, 0, K, maxs=84, hard=False)
    im.paste(t.rotate(-90, expand=True), (273, y + 1))


add('LOAD', 0, loading); add('NOWLOADI', 0, lambda im: loading(im, 40))
add('OP_WIN', 0, many(label('Program', (110, 12, 310, 56), fill=WHITE, font=S, maxs=36), label('Imperial Combat Revue', (90, 352, 320, 374),
    fill=(255, 225, 235), font=S, maxs=20)))
add('ITEM', 0, many(label('Items', (12, 228, 94, 251), fill=PINK, align='l', maxs=22), label('Back', (344, 196, 378, 214), maxs=15, pad=0)))
add('SYSTEM', 0, label('System', (18, 150, 90, 171), fill=PINK, align='l', maxs=20))
add('OPTION', 0, label('Options', (14, 343, 118, 368), fill=PINK, align='l', maxs=21))
add('SAVE_VM', 0, many(*[label('Port ' + p, (x + 3, 19, x + 73, 42), maxs=19) for p, x in zip('ABCD', (17, 109, 201, 294))],
    label('Start', (387, 206, 457, 236), maxs=26), label('Memory Card Select', (14, 245, 228, 270), fill=PINK, align='l', maxs=21)))
for f in ('SAVE_ADV', 'SAVE_SLG'):
    for i in (9, 10):
        add(f, i, over('Disc %d' % (i - 8), (2, 45, 60, 63), None, WHITE, (60, 70, 90), 1.5, 0, font=B, maxs=17))
add('SAVE_ADV', 12, label('File', fill=PINK, align='r', maxs=32, pad=6))
for i, t in enumerate(('Save', 'Load', 'Copy', 'Delete', 'Back'), 1):
    add('SAVE_COM', i, label(t, (22, 3, 72, 21), maxs=16))
add('MINISAKU', 0, label('Sakura Wars', (120, 200, 520, 290), fill=(255, 107, 214), font=S, maxs=60))
add('TL_BG0', 0, label('Sakura Wars', (404, 196, 630, 250), fill=(214, 60, 130), stroke=WHITE, sw=2, bg=None, font=S, maxs=44, hard=False))
serif = lambda t, r, z, a: label(t, r, bg=None, font=S, align=a, maxs=z, hard=False)
add('MSTAFF', 0, many(lambda im: blank(im, (0, 0, 640, 480), (255, 255, 255, 255)),
    serif('Executive Producer', (48, 40, 400, 66), 24, 'l'), serif('Shoichiro Irimajiri', (48, 68, 400, 112), 40, 'l'),
    serif('General Producer', (48, 142, 330, 168), 24, 'l'), serif('Oji Hiroi', (48, 170, 330, 214), 40, 'l'),
    serif('Original Character Design', (300, 152, 596, 178), 24, 'r'), serif('Kosuke Fujishima', (250, 180, 596, 224), 40, 'r'),
    serif('Scenario', (300, 256, 596, 282), 24, 'r'), serif('Satoru Akahori', (250, 284, 596, 328), 40, 'r'),
    serif('Music', (300, 360, 596, 386), 24, 'r'), serif('Kohei Tanaka', (250, 388, 596, 432), 40, 'r')))
for i in range(6):
    dark = lambda a: a.sum(-1) < 330
    add('SHINRIAD', i, many(lambda im: inpaint(im, (3, 8, 44, 74), lambda a: a.sum(-1) < 420, 1), lambda im: inpaint(im, (10, 76, 36, 112), lambda a: a.sum(-1) < 330, 1),
        label(str(i + 1), (6, 12, 42, 70), bg=None, font=S, maxs=52, hard=False)))
KARA = ('Darkness howls, torn asunder', 'The capital trembles', 'Our love song rings out', 'Warriors leap to the fray', 'Hearts forged in steel',
        'Maidens clad in armor', 'Scattering evil before us', 'We show the world justice', 'Run, swift as light, Combat Revue!', 'Roar with thunder!',
        'Imperial Combat Revue!', 'The city lights fade and die', 'The capital cowers', 'We paint it in rainbow hues', 'Passion in the dawn',
        'Maidens light the way', 'Until all evil falls')
for i, t in enumerate(KARA):
    add('KARAOKE', i, label(t, fill=WHITE, stroke=(8, 8, 24), sw=2, bg=(0, 0, 0, 0), font=B, maxs=19))

# chapter cards
W3 = (255, 255, 255)
add('title1', 0, title('1', "The Capital's Flowery\nCombat Revue", (236, 90, 170), W3, near((236, 90, 170), d=190), (55, 130, 590, 285), size=52))
add('title2', 0, title('2', 'The Enemy Is the\nBlack Nest Society', (10, 10, 10), W3, None, (30, 138, 596, 278), size=56))
add('title3', 0, title('3', 'Am I Unfit\nto Be Captain!?', (30, 24, 50), W3, None, (52, 130, 580, 278), size=56))
add('title4', 0, title('4', 'Runaway! Runaway!\nGreat Runaway!', (160, 140, 0), W3, None, (55, 122, 590, 354), size=56))
add('title5', 0, title('5', "Bloom, with\na Maiden's Pride!", [(90, 20, 150), (140, 10, 30)], W3, None, (55, 122, 592, 350), size=56))
add('title6', 0, title('6', 'The Imperial Capital\nCollapses!?', (150, 0, 0), W3, None, (74, 132, 512, 280), size=54))
add('title7', 0, title('7', 'Final Battle:\nTo the Last Breath!', WHITE, (30, 110, 220), None, (50, 120, 600, 300), size=54))
add('title8', 0, title('8', 'Peaceful Days\nAre for Dating!', (240, 100, 190), W3, None, (55, 122, 590, 356), size=56))
add('title9', 0, title('9', 'The Ultimate Weapon\nRevealed', (10, 10, 10), W3, None, (56, 132, 546, 280), size=54))
add('title10', 0, title('10', 'The Last Judgment', (10, 10, 10), W3, None, (70, 132, 500, 282), size=56))
bright = lambda a: a.min(-1) > 175
for n, t in (('bg1211', 'April, Taisho 12'), ('bg1212', "New Year's Day, Taisho 13"), ('bg1213', 'Tokyo, the Imperial Capital, Taisho 13')):
    add(n, 0, over(t, (20, 212, 556, 276), near((255, 255, 255), d=60) if n == 'bg1211' else bright, WHITE, (20, 20, 40), 1.5, 2, clear=(6, 204, 576, 284), font=S, maxs=56))

# battle
SP = {0: 'Wolf-Tiger Strike: Gordian Slash', 1: 'Evil-Smiting Sword: Cherry Blossom Burst', 2: 'Kanzaki Style: Butterfly Dance', 3: 'Snegurochka',
      4: 'Iris Marionnette', 5: 'Mini-Robos', 6: 'Hundred Fists', 7: 'Wolf-Tiger Strike: Peerless Might', 8: 'Evil-Smiting Sword: Hundred Flowers',
      9: 'Kanzaki Style: Phoenix Dance', 10: 'Perpetual Park', 11: 'Iris Jardin', 12: 'Sacred Beast Robos', 13: 'Shiho Kushanku', 14: 'None',
      21: 'Straight Slash', 23: 'Vanguard: Sky Blade', 24: 'Roar: Rock Breaker', 25: 'Thunder Break', 26: 'Six-Star Barrage', 28: 'Blaze: Clover Cannon',
      29: 'Ice Demon: Falling Leaves', 30: 'Thunder Dance: Peony', 32: 'Number of the Beast'}


NAVY = (47, 47, 87, 255)


def two(t, z=26):
    """Attack names break at the colon when one line would be tiny."""
    def op(im, st):
        blank(im, (0, 0) + im.size, NAVY)
        r = (3, 0, im.width - 3, im.height); f = C
        if ': ' in t and ImageFont.truetype(f, 20).getlength(t) > r[2] - 6:
            text(im, r, t.replace(': ', ':\n'), st, None, 0, f, 'c', 15, .98, hard=False)
        else:
            text(im, r, t, st, None, 0, f, 'c', z, hard=False)
    return op


for i, t in SP.items():
    add('namesp', i, lambda im, o=two(t): o(im, (215, 215, 215)))
LCD = {0: SP[0], 1: SP[1], 2: SP[2], 3: SP[3], 5: SP[5], 6: SP[6], 7: SP[7], 8: SP[8], 9: SP[9], 10: SP[10], 12: SP[12], 13: SP[13], 14: SP[21], 15: SP[23],
       16: SP[24], 17: SP[25], 18: SP[26], 19: SP[28], 20: SP[29], 21: SP[30], 22: SP[32], 23: 'Evil-Smiting Sword: Wild Blossoms',
       24: 'Kanzaki Style: Crimson Balsam', 25: 'Golden Gate', 27: 'Heavenly Rampart Break', 28: 'Kururu Break'}
NM = {0: 'Ogami', 1: 'Sakura', 2: 'Sumire', 3: 'Maria', 4: 'Iris', 5: 'Kohran', 6: 'Kanna', 14: 'Foot Soldier', 15: 'Matchlock', 16: 'Cannon', 17: 'Hook Claw',
      18: 'Acid Spray', 19: 'Acid Shell', 20: 'Satan', 21: 'Shadow', 22: 'Samurai', 23: 'Setsuna', 24: 'Rasetsu', 25: 'Miroku', 26: 'Tenkai', 28: 'Boar', 29: 'Deer',
      30: 'Butterfly', 31: 'Ayame', 33: 'Satan', 34: 'Hornets', 35: 'Guard', 38: 'Hydrant', 39: 'Oil Drum', 40: 'Cargo', 41: 'Steam Trike', 42: 'Parts',
      43: 'Factory', 44: 'Dark Vessel', 45: 'Shock Tower', 46: 'Car', 47: 'Rock', 51: 'Steam Stand'}


def plate(t):
    def op(im):
        import numpy as np       # letters are light grey on a metal plate: rebuild the plate from its text-free columns
        a = np.array(im); col = np.median(a[:, [0, 1, 2]], axis=1).astype('uint8')
        a[:, :] = col[:, None]; im.paste(Image.fromarray(a), (0, 0))
        text(im, (2, 0, im.width - 1, im.height), t, (215, 215, 215), (31, 31, 39), 1, C, 'l', 23, hard=False)
    return op


for i, t in NM.items():
    add('namechr', i, plate(t))
for i, t in {0: 'Koubu', 7: 'Jinbu', 14: 'Wakiji', 17: 'Demon', 20: 'Kamui', 23: 'Soukaku', 24: 'Ginkaku', 25: 'Kujaku', 26: 'Tenshou', 28: 'Fire Fudo', 29: 'Ice Fudo',
             30: 'Storm Fudo', 33: 'Demon King', 38: 'Terrain'}.items():
    add('nameunit', i, label(t, fill=(215, 215, 215), font=S, maxs=25, align='c', hard=False, bg=NAVY))
for i, j, t in ((5, 6, 'Move'), (7, None, 'Move'), (8, 9, 'ATK'), (10, 11, 'Attack'), (12, 13, 'Special'), (14, 15, 'Team'), (16, 17, 'DEF'), (18, 19, 'Charge'),
                (20, 21, 'Defend'), (22, 23, 'Heal'), (24, None, 'Info'), (25, None, 'Status'), (26, None, 'Map'), (27, None, 'Advice'), (28, None, 'End'),
                (29, None, 'Wait'), (30, 31, 'SP'), (32, None, 'Cover'), (46, None, 'Back')):
    z = 15 if i in (5, 7, 8, 16, 24, 28) else 20        # the bar's five words sit side by side
    add('newcom', i, label(t, pad=0, font=C, maxs=z, hard=True, bg=(0, 0, 0, 0), **wht))
    if j:
        add('newcom', j, label(t, pad=0, font=C, maxs=z, hard=True, bg=(0, 0, 0, 0), **dim))
for f, d in (('continue', {0: 'Return to Title', 1: 'Fight Again'}), ('start', {1: 'Retry', 2: 'Controls', 4: 'Suspend'}),
             ('yes_no', {1: 'Suspend battle?', 2: 'Fight again?', 3: 'Yes', 4: 'No', 6: 'Save the data?'})):
    for i, t in d.items():
        add('SLG:' + f, i, label(t, maxs=24, font=R, hard=True, **wht))
IW = dict(bg=NAVY, fill=(215, 215, 215), font=C, maxs=22, hard=False)
add('infowin', 4, lambda im: blank(im, (0, 0) + im.size, (0, 0, 0, 0)))      # counter after the turn number
add('infowin', 1, many(label('Durability', (34, 67, 108, 94), align='l', **IW), label('Spirit', (34, 99, 108, 126), align='l', **IW),
    *[label(t, (x, 146, x + 60, 171), **IW) for t, x in (('Attack', 92), ('Defense', 154), ('Move', 218))],
    *[label(t, (30, y, 92, y + 25), align='l', **IW) for t, y in (('Pilot', 181), ('Armor', 213), ('Trust', 245), ('Total', 277), ('Special', 325))]))

# minigames
HANDS = ('Five Lights', 'Four Lights', 'Rainy Four', 'Three Lights', 'Boar-Deer-Fly', 'Red Poetry', 'Blue Poetry', 'Moon Viewing', 'Flower Viewing',
         'Ribbons', 'Animals', 'Chaff')
EXPL = ('Collect all five cards\nabove. The highest hand.', 'Any four of the Five\nLights, except Rain.', 'Three Lights plus Rain.\nWorth less than Four Lights.',
        'Any three of the Five\nLights, except Rain.', 'Three ribbon cards\nwith writing on them.', 'Three blue ribbon cards.',
        'The Boar, the Deer and\nthe Butterfly: all three\ncards above.', 'A drink under the moon.\nA bargain: it takes\nonly two cards.',
        'A drink among blossoms.\nA bargain: it takes\nonly two cards.', 'Five ribbon cards.\n+1 mon for each\nextra card.', 'Five animal cards.\n+1 mon for each\nextra card.',
        'Ten chaff cards.\n+1 mon for each\nextra card.')
for i, t in enumerate(HANDS):
    add('YAKU', i, label(t, font=C, maxs=22, pad=0, bg='corner'))
for i, t in enumerate(('15 mon', '10 mon', '8 mon', '6 mon', '3 mon', '1 mon', 'Back to Menu')):
    add('YAKU', 12 + i, label(t, font=R, maxs=24, align='r' if i < 6 else 'c'))
for i, t in enumerate(EXPL):
    add('YAKU', 19 + i, label(t, font=R, maxs=22, align='l', valign='t', lead=1.3))
for i, k in enumerate((11, 9, 10, 7, 8, 6, 4, 5, 0, 3, 1, 2)):
    add('MM_BUN', i, label(EXPL[k], fill=(210, 210, 180), font=R, maxs=22, align='l', lead=1.3, hard=False))
for i, t in enumerate(('Chaff', 'Ribbons', 'Animals', 'Moon Viewing', 'Flower Viewing', 'Boar-Deer-Fly', 'Red Poetry', 'Blue Poetry', 'Five Lights', 'Three Lights',
                       'Four Lights', 'Rainy Four', 'Stop', 'Koi-Koi', 'Dealer', 'Total')):
    add('MM_YAKU', i, label(t, fill=(250, 240, 140), stroke=(16, 60, 30), sw=1.3, font=C, maxs=24))
add('MM_YAKU', 17, label('mon', fill=WHITE, stroke=(20, 20, 60), sw=1.2, font=C, maxs=18, pad=0))
add('YAKU_END', 0, label('Returning\nto the menu.', maxs=28, align='l', font=R, stroke=(255, 236, 200), sw=1))
add('MC_MOJI1', 6, label('Round', fill=WHITE, stroke=(30, 50, 110), sw=1.5, font=B, maxs=22, pad=0))
add('MC_MOJI1', 7, label('Overtime', fill=WHITE, stroke=(30, 50, 110), sw=1.5, font=B, maxs=22, pad=0))
for i in range(10):
    t = i % 5 / 4
    top, bot = (int(200 - 60 * t), 0, int(140 + 90 * t)), (int(110 - 30 * t), 40, 250)
    add('MC_MOJI2', i, label('Koi-Koi!!' if i < 5 else 'Stop!', fill=[top, bot], stroke=(255, 225, 0), sw=3, font=B, maxs=80))
YG = dict(fill=[(255, 230, 40), (255, 130, 20)], stroke=(90, 20, 90), sw=2.5, font=B)
add('CONTINUE', 0, label('Continue?', maxs=30, bg=(0, 0, 0, 0), **YG))
for i, t in enumerate('End!', 1):
    add('CONTINUE', i, label(t, maxs=40, bg=(0, 0, 0, 0), **YG))
for i, t in enumerate(('Sake cup counts as chaff', 'Rain cards count as chaff', 'Moon/Flower Viewing', 'Dora hands (a chance to double your points!)', 'Done')):
    add('MCCONFIG', i, card(t, maxs=26, align='l'))
add('MCCONFIG', 5, card('On', font=B, maxs=30, pad=0)); add('MCCONFIG', 6, card('Off', font=B, maxs=30, pad=0))
for i, t in enumerate(('Koi-Koi\nWars', 'For\nBeginners', 'House\nRules', 'Quit\nPlaying', 'Guide to\nthe Hands', None, 'Challenge\na Girl')):
    if t:
        add('MC_MENU', i, card(t, rect=(15, 15, 145, 81), font=B, maxs=28, pad=3, lead=1.0))
add('MC_MENU', 7, card('Select with the directional buttons\nand confirm with the A Button.', maxs=24, align='l', lead=1.25))
for i in (0, 1):
    add('MC_BACK', i, label('Back\nto\nMenu', (7, 7, 137, 185), font=K, maxs=46, pad=5, hard=False))
for i, t in enumerate(('Sakura Shinguji', 'Kanna Kirishima', 'Sumire Kanzaki', 'Kohran Li', 'Maria Tachibana', 'Iris Chateaubriand', 'Ayame Fujieda')):
    add('MC_NAME', i, label(t, (20, 20, 204 if i in (4, 5) else 140, 364), bg=(230, 222, 214, 255), font=S, rot=-90, maxs=74, hard=False))
RY = dict(fill=[(250, 20, 0), (255, 235, 40)], stroke=(40, 0, 0), sw=3, font=K, bg=(0, 0, 0, 0))
add('MC_SHOUB', 0, label('Win! ', maxs=100, pad=12, **RY)); add('MC_SHOUB', 1, label('Lose ', maxs=100, pad=10, **RY))
add('MC_MOJI1', 8, label('D', (4, 4, 27, 27), bg=(0, 98, 222, 255), fill=WHITE, font=B, maxs=24, pad=0, hard=False))       # dealer
add('TSTTITLE', 0, label('Koi-Koi Wars', (120, 440, 520, 478), fill=(200, 20, 40), stroke=WHITE, sw=2, bg=None, font=S, maxs=36, hard=False))
for i, t in enumerate(('Akihiko', 'Masamichi', 'Keisuke', 'Takeshi', 'Yuichi', 'Koichi', 'Toru', 'Chie', 'Kiyomi', 'Masako', 'Tomoko', 'Toshie', 'Masami', 'Ayumi', 'Mitsuko'), 1):
    add('NAME%02d' % i, 0, label(t, fill=WHITE, maxs=27, align='l', font=R))
for f, L in (('CMDHANA', ('Select Card', 'Confirm', 'Cancel')), ('CMDMAIGO', ('Select Child', 'Confirm', 'Confirm')), ('CMDRYORI', ('Select', 'Confirm', 'Confirm')), ('CMDSETSU', ('Next Hand', 'End Guide')),
             ('CMDSHOT', ('Move Sight', 'Fire!', 'Fire!')), ('CMDSLOT', ('Spin Reels', 'Stop', 'Stop', 'Stop')), ('CMDSOUJI', ('Left / Right',)), ('CMDSWIM', ('Left / Right', 'Swim', 'Swim'))):
    for i, t in enumerate(L):
        add(f, i, card(t, maxs=24, align='l', pad=6))
J = {'J_HANA0': "Right, Ogami, time for some hanafuda!\nBest of three rounds!\nSee \"Guide to the Hands\" for the hands.",
     'J_HANA1': 'Hanafuda duel with Kohran!\nReach 20 mon in three rounds!\nSee "Guide to the Hands" if you need it.',
     'J_MAIGO0': "Captain! Let's get these kids back to\ntheir parents, quick!\nAnd don't forget their names!",
     'J_MAIGO1': "Captain! Let's get these kids back to\ntheir parents, quick!\nThink you can do it in one minute?",
     'J_RYORI0': "Let's see what you can do, Captain.\nI'll be grading you\nout of 100 points.",
     'J_RYORI1': "Let's see what you can do, Captain.\nYou need 90 points\nor more to pass.",
     'J_SHOT0': 'Welcome to the shooting gallery!\nYour ammunition is unlimited.\nKnock down as many ogres as you can.',
     'J_SHOT1': 'Welcome to the shooting gallery!\nYour ammunition is unlimited.\nAim for 95 points, and good luck!',
     'J_SLOT0': 'Spin the slots ten times\nand get 150 points or more!\nPretty please, Big Brother!',
     'J_SLOT1': 'Spin the slots ten times\nand get 300 points or more!\nPretty please, Big Brother!',
     'J_SOUJI0': "All right, Ogami, cleaning time!\nWipe the floor to the far end\nwithout bumping into the boxes!",
     'J_SWIM0': "E-Excuse me, Ogami!\nI, of all people, am drowning!\nWon't you hurry and save me!?",
     'J_SWIM1': 'Dodge the oncoming mines with grace\nand press the button to swim!\nYour target time is 20 seconds!'}
for n, t in J.items():
    add(n, 0, card(t, maxs=25, align='l', lead=1.3))
BL = dict(fill=[(110, 150, 255), (50, 50, 230)], stroke=(225, 70, 120), sw=1.8, font=B, maxs=36, bg=(0, 0, 0, 0))
for n, t in (('MMHAN_JI', 'Flowers & Storms'), ('MMMAI_JI', 'Oh, Lost Kids!'), ('MMPL_JI', "Capital Flying Fish"), ('MMRYO_JI', 'Khorosho Cooking'),
             ('MMSHA_JI', 'Shooting Star'), ('MMSLT_JI', 'Dress-Up Show'), ('MMSOJ_JI', "Let's Get Cleaning!")):
    add(n, 0, label(t, **BL))
add('MM_FONTA', 0, label('No Mouse', (22, 9, 158, 39), maxs=26, hard=False))
for i, t in {1: 'And then?', 2: 'Controls', 3: 'Practice', 4: 'Try Again', 5: 'Port', 6: 'Quit', 7: 'Erase Data', 8: 'Resume', 9: 'Start', 10: 'Port 1P', 11: 'Port 2P',
             12: 'The Hands', 13: '1st', 14: '2nd', 15: '3rd', 16: 'm', 17: 's', 18: 'pt'}.items():
    add('MM_FONTA', i, card(t, maxs=24, font=R, pad=0))
add('MM_FONTA', 20, label('No', (6, 5, 58, 27), maxs=20, hard=False)); add('MM_FONTA', 21, label('Rankings', **BL))
add('MM_PLAY', 0, label('Practice Mode...', fill=WHITE, stroke=(8, 8, 24), sw=1.2, maxs=25, align='l'))
for f in ('MM_TIME', 'MM_TIME2', 'MM_TIME3'):
    for i, t in ((13, 'm'), (14, 's'), (15, 'Left')):
        add(f, i, label(t, fill=(225, 255, 255), stroke=(8, 8, 24), sw=1, font=C, maxs=25, pad=0))
def sign(t):
    def op(im):
        x = im.getchannel('A').getbbox()[2] - 9; r = (7, 7, x, 31); blank(im, r, (255, 239, 214, 255))
        text(im, r, t, (24, 24, 90), None, 0, B if t[0] in '\u2193\u2191' else S, maxs=23, hard=False)
    return op


for i, t in enumerate(("Servants' Room 3", "Servants' Room 4", '2F Dining Hall', 'Living Room', 'Lobby', 'Bedroom 3', 'Bedroom 4', '\u2193 1F', '2F Private Room', "Servants' Room 1",
                       "Servants' Room 2", '1F Dining Hall', 'Parlor', 'Kitchen', 'Waiting Room', 'Entrance Hall', 'Bedroom 1', 'Bedroom 2', '\u2191 2F', '1F Private Room')):
    add('fuka_kan', i, sign(t))


def lcd(t):
    def op(im):
        c = im.crop((3, 3, im.width - 3, im.height - 3)); hi, lo = max(c.get_flattened_data()), min(c.get_flattened_data())
        blank(im, (2, 2, im.width - 2, im.height - 2), hi); text(im, (3, 1, im.width - 3, im.height - 1), t.replace(': ', ':\n') if len(t) > 22 else t, lo[:3],
                                                                  None, 0, C, maxs=26, lead=.95, hard=True)
    return op


for i, t in LCD.items():
    add('lcdsp', i, lcd(t))


def lcdstr(s):
    """VMU screen labels, set in the sheet's own 5x7 capitals (A = 29)"""
    def put(im, t, x, y, step=6, inv=False):
        for c in t:
            g = s.get(29 + ord(c) - 65)
            im.paste(ImageOps.invert(g.convert('RGB')) if inv else g, (x, y)); x += step
    for i, t in ((6, 'STATUS'), (7, 'ORDERS'), (8, 'TARGET'), (9, 'DANGER'), (10, 'DANGER')):
        im = s.get(i); hi, lo = max(im.get_flattened_data()), min(im.get_flattened_data()); inv = i == 9
        blank(im, (5, 0, 43, 12), lo if inv else hi)
        put(im, t, 6, 3, inv=inv); s.put(i, im)
    for i, t in ((11, 'HP'), (12, 'SP')):
        im = s.get(i); blank(im, (0, 0, 13, 9), max(im.get_flattened_data())); put(im, t, 0, 1, 5); s.put(i, im)
    for i, t, y in ((4, 'OK', 11), (5, 'NO', 3)):
        im = s.get(i); hi = max(im.get_flattened_data()); blank(im, (0, y - 1, 11, y + 7), hi); put(im, t, 0, y, 5); s.put(i, im)


def curtain(im):
    """Last picture of the general ending: the same art without the end mark is ge_02"""
    import ex, pfs
    from gdi import Gdi
    a = sw1_spr.Spr(pfs.members(Gdi(ex.disc('s1d2')).read('EDCG.PFS'))['ge_02.spr']).get(0)
    im.paste(a.crop((490, 310, 640, 445)), (490, 310))
    text(im, (478, 330, 632, 440), 'The End', (60, 60, 60), (225, 225, 225), 3, font=K, maxs=48, hard=False)


END = dict(fill=(16, 8, 8), stroke=(239, 222, 206), sw=7, font=K, bg='corner', pad=0)
for n in ('AI', 'KA', 'MA', 'SA', 'SU'):
    add(n + '_11', 0, label('The\nEnd', maxs=58, lead=1.0, **END))
add('KO_11', 0, label('The End', maxs=58, **END))
add('GE_03', 0, curtain)
T.setdefault('LCDSTR', {})
SLG = {'CONTINUE', 'START', 'YES_NO'}


def patch(name, d, slg=False):
    k = os.path.splitext(os.path.basename(name))[0].upper()
    if k == 'LCDSTR':
        s = sw1_spr.Spr(d); lcdstr(s); return s.save()
    ops = T.get(('SLG:' if slg and k in SLG else '') + k)
    if not ops:
        return d
    s = sw1_spr.Spr(d)
    for i, op in ops.items():
        im = s.get(i)
        if im:
            op(im); s.put(i, im)
    return s.save()


T = {(k if not k.startswith('SLG:') else 'SLG:' + k[4:].upper()): v for k, v in T.items()}
