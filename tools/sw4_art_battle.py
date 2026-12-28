"""Sakura 4, battles and event pictures: unit cards, cut-in names, battle interface, opening of the first battle (credits, plates, titles), quotes of the staff roll, cards and signs of CG_ALL1.DAT"""
import functools
import numpy as np
from PIL import ImageChops, ImageFilter
from sw3_gfx import *
from sw3_art_battle import letter

P = 's4:SLG/'
WHITE, BLACK = (255, 255, 255), (0, 0, 0)


# --- unit cards ---------------------------------------------------------------------------------------------------------------
def line(cuts, t, top=20, low=14, **k):
    """op: t drawn once at the size it has on the screen and cut into its pieces (x, y, width) of the sheet; squeezed sideways when it is too long for size low"""
    def op(im):
        h = k.get('h', 24); w = sum(c[2] for c in cuts); bg = G.mode(im, (cuts[0][0], cuts[0][1], cuts[0][0] + cuts[0][2], cuts[0][1] + h)); s = Image.new('RGBA', (w, h), bg); x = 0
        z = next((z for z in range(top, low, -1) if G.lines(t, K, z, 0, 1)[2] <= w - 10), low); a = k.get('align', 'c'); L = Image.new('RGBA', (w, h), WHITE + (0,))
        letter(L, (4 if a == 'l' else 3, -1, w - 4, h - 1), t + ' ', [(238,) * 3], z, font=K, align='l' if a == 'l' else 'c')
        if a == 'r': b = L.getbbox(); L = ImageChops.offset(L, w - 1 - b[2], 0)
        m = L.getchannel('A'); sh = ImageChops.offset(m, 2, 2).filter(ImageFilter.GaussianBlur(.6)).point(lambda v: v * 6 // 10); s.alpha_composite(Image.composite(Image.new('RGBA', s.size, BLACK + (255,)), Image.new('RGBA', s.size), sh)); s.alpha_composite(L)
        for cx, cy, cw in cuts: im.paste(s.crop((x, 0, x + cw, h)), (cx, cy)); x += cw
    return op


def card(at, *parts):
    """parts = (number of the sheet, pieces, text ..)"""
    for n in {p[0] for p in parts}: T[P + '%s#%d' % (at, n)] = both(*[line(c, t, **(k[0] if k else {})) for i, c, t, *k in parts if i == n])


LONG = dict(align='l', top=18, low=15)
IMP, PAR, KB = 'Imperial Combat Revue, Flower Division', 'Paris Combat Revue, Flower Div. Vice Captain', 'Koubu Type 2'
for g, at, short, name, move in (
        (1, '50e8', 'Ogami', 'Ichiro Ogami', 'Wolf-Tiger Strike: All the Gods'), (1, '15168', 'Sakura', 'Sakura Shinguji', 'Evil-Smiting Sword: Cherry Blossoms Ascending'),
        (1, '251e8', 'Sumire', 'Sumire Kanzaki', 'Kanzaki Wind-and-Dust Style: Peacock Dance'), (1, '35268', 'Maria', 'Maria Tachibana', 'Lednik'), (1, '452e8', 'Kanna', 'Kanna Kirishima', 'Kushanku'),
        (1, '55368', 'Iris', 'Iris', 'Iris Prodigieux Jean-Paul'), (1, '653e8', 'Kohran', 'Kohran Li', 'Mini-Robos Type 2'), (1, '75468', 'Orihime', 'Orihime Soletta', 'O Sole Mio'), (1, '854e8', 'Leni', 'Leni Milchstrasse', 'Blauer Vogel'),
        (3, '1832c', 'Erica', 'Erica Fontaine', 'Évangile'), (3, 'ac85c', 'Glycine', 'Glycine Bleumer', 'Guerre Sainte'), (3, 'bc8dc', 'Coquelicot', 'Coquelicot', 'Marche Chaton'),
        (3, 'cc95c', 'Lobelia', 'Lobelia Carlini', 'Caldo Prigione'), (3, 'dc9dc', 'Hanabi', 'Hanabi Kitaoji', 'Snow, Moon, Wind and Flowers')):
    card('G%02d/CMAP%02d.GRCT@%s' % (g, g, at), (0, [(0, 80, 80), (0, 104, 128)], IMP[:-5] + '. Captain' if short == 'Ogami' else IMP if g == 1 else PAR), (1, [(88, 24, 40), (96, 72, 32)], short), (1, [(0, 0, 128), (0, 24, 80)], name),
         (1, [(0, 96, 128)], KB if g == 1 else 'Koubu-F2'), (1, [(0, 48, 128), (0, 72, 96)], move, LONG))

STRIKE = 'Wolf-Tiger Strike: '
for f, short, move in (('COQUELICOT', 'Coquelicot', 'Amour Sorcière'), ('ERICA', 'Erica', 'Bénédiction'), ('GLYCINE', 'Glycine', 'Éternel Amour'), ('HANABI', 'Hanabi', 'Blossom, Bird, Wind, Moon'), ('IRIS', 'Iris', 'Fantastique Baiser'),
                       ('KANNA', 'Kanna', 'White Wolf Fist'), ('KOURAN', 'Kohran', 'Heaven and Earth Storm'), ('LOBELIA', 'Lobelia', 'Amore Senza Fine'), ('MARIA', 'Maria', 'Budushcheye'), ('ORIHIME', 'Orihime', 'Duetto'), ('RENI', 'Leni', 'Glücklichkeit'),
                       ('SAKURA', 'Sakura', 'Cherry Blossoms Resplendent'), ('SUMIRE', 'Sumire', 'Dance of One Breath')):
    n = f != 'SUMIRE'; card('UNITS/%s_S.GRCT@%s' % (f, '1498' if f == 'IRIS' else '1534'), (n, [(88, 24, 40), (96, 72, 32)], 'Soubu'), (n, [(0, 0, 128), (0, 24, 80)], 'Ogami & ' + short), (n, [(0, 48, 128), (0, 72, 96)], STRIKE + move, LONG))

MASK = [(80, 48, 48), (96, 96, 24)], [(0, 0, 128)], [(0, 24, 128), (0, 48, 80)], [(0, 72, 128), (0, 96, 96)]
ONI = [(64, 0, 64)], [(64, 24, 64), (0, 72, 96)], [(64, 48, 64), (0, 96, 112)], [(96, 72, 32), (112, 96, 16)]
THING = [(0, 96, 72)], [(64, 0, 64), (64, 24, 64), (64, 48, 64), (0, 72, 16)], [(16, 72, 112)], [(72, 96, 48)]
CAR = THING[0], THING[2], THING[1], THING[3]
SHIP = [(0, 96, 72)], [(0, 0, 128), (0, 48, 80)], [(0, 24, 128), (0, 72, 80)], [(72, 96, 48)]
NAGA = [(80, 24, 48), (96, 96, 24)], [(0, 0, 128), (0, 24, 80)], [(0, 48, 128)], [(0, 72, 128), (0, 96, 96)]
OLD = 'Eternally Unchanging: '
for g, at, form, *texts in ((2, '65854', MASK, 'Shikami', '? ? ?', 'Demon Automaton Shikami', OLD + "Earth God's Wrath"), (3, 'a07a4', MASK, 'Hakushiki', '? ? ?', 'Demon Automaton Hakushiki', OLD + "Heaven God's Rebuke"),
        (2, '7190c', ONI, 'Green Oni', 'Oni Shikigami "Green"', 'Demon Automaton Steam Oni'), (2, '79954', ONI, 'Red Oni', 'Oni Shikigami "Red"', 'Demon Automaton Steam Oni'), (2, '8199c', ONI, 'Blue Oni', 'Oni Shikigami "Blue"', 'Demon Automaton Steam Oni'),
        (2, '899e4', THING, 'Crimson Lotus', 'Bell Shikigami "Crimson Lotus"', 'Weapon'), (2, '91a2c', THING, 'Iron Fence', 'Hanayashiki Central Fence', 'Terrain'), (3, '80684', THING, 'Gold Barrier', 'Gold Barrier', 'Terrain'), (3, '886cc', THING, 'Cursed Bow', 'Drum Shikigami "Cursed Bow"', 'Weapon'),
        (5, 'd088', THING, 'Feather Robe', 'Feather Robe', 'Weapon'), (5, '150d0', THING, 'Feather Robe', 'Feather Robe', 'Weapon'), (3, '90714', CAR, 'Car', 'Passenger Car', 'Kanzaki Motors'), (3, '9875c', CAR, 'Bus', 'City Bus', 'Grand Imperial Transit'),
        (4, '1e8c', SHIP, 'Pipe', 'Air Battleship Mikasa', 'Power Pipe'), (4, 'bf0c', SHIP, 'Panel', 'Air Battleship Mikasa', 'Secondary Gun Control Panel'), (4, '15f8c', NAGA, 'Nagayasu', 'Nagayasu Okubo', 'Shintai', OLD + 'Spirit of the Five Elements'), (5, 'fd0', NAGA, 'Nagayasu', 'Nagayasu Okubo', 'Shintai')):
    card('G%02d/CMAP%02d.GRCT@%s' % (g, g, at), *[(0, c, t) for c, t in zip(form, texts)], (0, form[3], (texts + ['None'])[3], LONG))

for i, t in enumerate(['Flower Division', 'Crimson Division', 'Azure Division', 'Guardian Division', 'Battle Division', 'Capital Division', 'Paris Division', 'Eastern Division', 'Grown-Up Division', 'Mini Division', 'Shining Star Div.', 'Noble Division', 'Gold & Silver Div.',
                       'Rival Division', 'Cherry Blossom Div.', 'Gourmet Division', 'Martial Way Div.', 'Stylish Division', 'Gag Division', '~ Absolute Justice ~'], 1):
    card('UNITS/KUMI_%02d.GRCT@25c' % i, (0, [(0, 0, 64), (0, 24, 16)], t, dict(align='l', top=15, low=13)), *[(1, [(0, 0, 64), (0, 24, 64)], 'Ogami Combat Revue' + ',' * (i < 20), dict(align='r', top=15, low=13))] * (i in (1, 6, 8, 11, 14, 16, 18, 19, 20)))

for f, t in {'COQUELICOT_F2_N.BC@e1130': 'Coquelicot', 'IRIS_K2_N.BC@170b44': 'Iris', 'KOURAN_K2_N.BC@13bd78': 'Kohran Li', 'COQUELICOT_S_N.BC@f2ce8': 'Ichiro Ogami', 'ERICA_F2_N.BC@b9cbc': 'Erica Fontaine', 'GLYCINE_F2_N.BC@da888': 'Glycine Bleumer',
             'HANABI_F2_N.BC@dc4d8': 'Hanabi Kitaoji', 'KANNA_K2_N.BC@1492c4': 'Kanna Kirishima', 'LOBELIA_F2_N.BC@112aec': 'Lobelia Carlini', 'MARIA_K2_N.BC@c81d0': 'Maria Tachibana', 'ORIHIME_K2_N.BC@ef8a8': 'Orihime Soletta',
             'RENI_K2_N.BC@1098d0': 'Leni Milchstrasse', 'SAKURA_K2_N.BC@fa37c': 'Sakura Shinguji', 'SUMIRE_K2_N.BC@101890': 'Sumire Kanzaki'}.items():
    def cutin(im, n, t=t):       # one line of 32 pixel rows: left picture (#1) row 1, row 2, right picture (#0) row 1, row 2
        L = Image.new('RGBA', (128, 64)); L.paste(im, ((1 - n) * 64, 0)); L.paste(im, (n * 64, 0)); line([(0, 0, 64), (0, 32, 64), (64, 0, 64), (64, 32, 64)], t, 28, h=32, align='l')(L); return L.crop(((1 - n) * 64, 0, (2 - n) * 64, 64))
    if t in ('Coquelicot', 'Iris', 'Kohran Li'): T[P + 'UNITS/%s#0' % f] = line([(0, 0, 64), (0, 32, 64)], t, 28, h=32, align='l')
    else: T.update({P + 'UNITS/%s#%d' % (f, n): functools.partial(cutin, n=n) for n in (0, 1)})


# --- battle interface ---------------------------------------------------------------------------------------------------------
UI = P + 'G01/SMAP01.ESM@15b95c#%d'


def cell(x, y, w, t, size=17, align='c', bold=True):
    """white word on the black (bold = commands) or half transparent (statistics) ground of the sheet"""
    def op(im):
        r = x, y, x + w, y + 24; im.paste(BLACK + (255 if bold else 136,), r); f = dict(font=C, align=align)
        if not bold: letter(im, (x + 3, y + 1, x + w, y + 24), t, [BLACK], size, **f)
        letter(im, (x + 2, y, x + w - 2, y + 23), t, [(238,) * 3], size, **f)
    return op


def lamp(x, t='DEF'):
    def op(im):
        blank = {108: 136, 192: 136, 220: 164}.get(x); r = x + 2, 234, x + 26, 254
        if blank: c = [WHITE] if x != 192 else [(240, 130, 165)]; im.paste(im.crop((blank, 232, blank + 28, 256)), (x, 232))
        else: c = [(85, 51, 60)]; b = np.array(im.crop((136, 232, 164, 256))).astype(float); b[..., :3] = b[..., :3] * np.array([.16, .1, .12]) + (18, 0, 5); im.paste(Image.fromarray(b.astype('u1')).crop((3, 3, 25, 21)), (x + 3, 235))
        letter(im, r, t, c, 16, font=B)
    return op


stat = functools.partial(cell, size=16, bold=False)
T[UI % 2] = both(*[cell(i % 4 * 56, i // 4 * 24, 56, t) for i, t in enumerate(['Undo', 'End', 'Info', 'Call', 'Cover', 'Captain', 'System', 'Aerial'])], cell(0, 48, 104, 'Options'), cell(104, 48, 104, 'Suspend'), cell(0, 72, 92, 'Ranged Attack', 16), cell(92, 72, 92, 'Melee Attack', 16),
                 *[stat(i * 48, 96 + r * 24, 48, t) for r, L in enumerate([['Durability', 'Spirit', 'Attack', 'Defense', 'Action'], ['Ability', 'Trust', 'Total', 'Heal', 'Charge']]) for i, t in enumerate(L)], stat(208, 48, 48, 'Special'), stat(184, 72, 34, 'Left:'), stat(234, 72, 22, ''),
                 stat(80, 144, 48, 'Move', align='r'), stat(128, 144, 48, 'Attack', align='r'), stat(176, 144, 44, 'Range', align='l'), stat(80, 168, 96, 'Disabled'), *map(lamp, (80, 108, 192, 220)))


def plate(x, y, t, c):
    def op(im):
        im.paste(BLACK + (136,), (x, y, x + 38, y + 21)); L = Image.new('RGBA', (38, 21), (0,) * 4)
        letter(L, (2, 2, 38, 21), t, [BLACK], 16, font=B); letter(L, (1, 1, 37, 20), t, [(c,) * 3], 16, font=B); im.alpha_composite(L, (x, y))
    return op


T[UI % 1] = both(*[plate(2 + i * 44, y, t, c) for y, L in ((40, [('Charge', 238), ('Defend', 238), ('Heal', 238), ('Activate', 238)]), (68, [('Charge', 119), ('Defend', 119), ('Heal', 119), ('Cancel', 238)])) for i, (t, c) in enumerate(L)])


def tactics(im):
    """black word, tall as the Japanese letter, with a coloured glow on the striped tile; the clean stripes are those left of the 1"""
    a = np.array(im).astype(float); old = a.copy(); stripes = np.median(a[:36, 3:7, :3], 1); lit = np.maximum(stripes / stripes.max(), .45)
    for r, (t, h) in enumerate([('Wind', 21), ('Forest', 23), ('Fire', 21), ('Mountain', 24)]):
        L = Image.new('L', (900, 200)); ImageDraw.Draw(L).text((9, 9), t, 255, G.lines(t, C if r in (1, 3) else B, 20, 0, 1)[0]); m = Image.new('L', (38, 36)); m.paste(L.crop(L.getbbox()).resize((34, h), Image.LANCZOS), (2, 18 - h // 2))
        g = np.clip(np.asarray(m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.3))) / 255 * 1.7, 0, 1)[..., None]; m = np.asarray(m)[..., None] / 255
        for x in (120, 160, 200):
            o = old[r * 36 + 3:r * 36 + 33, x + 3:x + 37, :3].reshape(-1, 3); hot = o[np.argsort(o.sum(-1))[-40:]].mean(0) * lit
            b = stripes[:, None] * (1 - g) + hot[:, None] * g; b = b * (1 - m) + stripes[:, None] * .22 * m; a[r * 36 + 3:r * 36 + 33, x + 3:x + 37, :3] = b[3:33, 2:36]
    return Image.fromarray(a.clip(0, 255).astype('u1'))


T[UI % 0] = tactics


# --- opening of the first battle: brush title --------------------------------------------------------------------
def column(box, t, ink, size, at=(4, 92, 252, 164)):
    def op(im): bg = G.mode(im, (0, 0, 9, 9)); im.paste(bg, box); word(im, at, t, ink, font=K, size=size)
    return op


T[P + 'G01/E/EV01001EFF00.BT1@984#0'] = column((92, 8, 164, 248), 'Sakura Wars 4', WHITE, 38)
T[P + 'G01/E/EV01001EFF00.BT1@20aec#0'] = column((92, 4, 164, 252), '~ Fall in Love, Maiden ~', WHITE, 26)

# --- cards of CG_ALL1.DAT ---------------------------------------------------------------------------------------------------------
import sw3_art_titles as P3, sw4_art_system as P4       # logos of the title screens
CG = 's4:ADVDATA/CG_ALL1.DAT@%s#0'
T[CG % '4904008'] = column((280, 100, 360, 330), 'Fall in Love, Maiden ', BLACK, 30, (120, 180, 520, 250))


def end(y):
    def op(im): im.paste(WHITE + (255,), (480, y, 636, y + 100)); word(im, (450, y, 638, y + 96), 'The End ', BLACK, font=K, size=44, align='r', hard=True)
    return op


T[CG % '1f90808'], T[CG % '4754008'] = end(300), end(332)


@functools.partial(T.__setitem__, CG % '4710808')
def _(im):
    r = 520, 364, 616, 446; a = np.asarray(im.crop(r).convert('RGB')).astype(int); pink = (a[..., 0] > 205) & (a[..., 0] - a[..., 1] > 55) & (a[..., 2] - a[..., 1] > 8) & (a[..., 2] > 110)
    k = P3.wide(pink, 5); fill(im, r, lambda _: k, 1); word(im, (500, 374, 636, 442), 'The End ', [(255, 150, 185), (255, 96, 148)], (72, 48, 58), 2.2, font=K, size=38)


T[CG % '46cb808'] = P4.logo((.3265, 428.2, .302, 344.82), sat=255)


# --- sepia cards of the four games in the staff roll ---------------------------------------------------------------------------
def sepia(L):
    a = np.asarray(L).astype(float); c = a[..., :3]; g = c @ (.3, .59, .11); o = (c * .2 + g[..., None] * .75 + (50, 28, 22)).clip(0, 255); o[c[..., 1] > c[..., 0] + 25] = 122, 110, 104      # last = blue and green of the numbers
    return Image.fromarray(np.dstack([o, a[..., 3]]).astype('u1'))


def old_logo(M, layer, mask, ribbon=None, behind=None, orange=None, wide=None, exact=False):
    """Japanese letters (mask) of a logo filled up, English layer over it; all as on the title screen, moved by M (wide = other M for the layer; exact = the mask is only an area, find the letters in it). ribbon: its inside, one colour per row; orange = place of the small "Sakura Wars\""""
    def op(im):
        ax, bx, ay, by = M; m = P3.mapped(P3.flat(mask(), WHITE), M, im.size).getchannel('A').point(lambda v: 255 if v > 60 else 0)
        if orange: m.paste(255, orange)
        k = np.asarray(m) > 0; k &= not exact or P3.wide(P3.busy(im, 7, 30), 7); fill(im, (0, 0) + im.size, lambda _: k, 1)
        if behind: b = sepia(P3.mapped(behind(), M, im.size)); b.putalpha(ImageChops.multiply(b.getchannel('A'), m)); im.alpha_composite(b)
        if ribbon: x0, y0, x1, y1 = (round(v) for v in (ribbon[0] * ax + bx, ribbon[1] * ay + by, ribbon[2] * ax + bx, ribbon[3] * ay + by)); a = np.array(im); a[y0:y1, x0:x1] = a[y0:y1, x0 - 1:x0]; im.paste(Image.fromarray(a))
        im.alpha_composite(sepia(P3.mapped(layer(), wide or M, im.size)))
    return op


def no_subtitle(): L = P4.letters().copy(); clear(L, (0, 284, 640, 480)); return L


T[CG % '7074808'] = old_logo((.437, 333.15, .434, 222.45), no_subtitle, P4.japanese, orange=(372, 330, 504, 346), wide=(.455, 328.5, .45, 219.5))
T[CG % '71c1808'] = old_logo((.44, 334, .444, 220), P4.letters, P4.japanese, P4.RIBBON, P4.behind)
T[CG % '711b008'] = old_logo((.4475, 19.6, .4425, 216.6), lambda: P3.logo()[0], lambda: P3.area(P3.OLD), (152, 289, 482, 319), exact=True)


@functools.partial(T.__setitem__, CG % '6fd2008')
def _(im):
    """the letters stood across a plate with an emblem: the plate is drawn anew from its clean parts, the English goes across its middle"""
    old = im.convert('RGB')
    for (x0, y0, x1, y1), dx in ((174, 243, 224, 272), 50), ((102, 360, 166, 388), 118), ((103, 296, 117, 366), -14), ((208, 264, 222, 340), 14):       # paper of the same height beside the letters
        m = Image.new('L', im.size); m.paste(255, (x0, y0, x1, y1)); im.paste(ImageChops.offset(old, -dx, 0).convert('RGBA'), (0, 0), m.filter(ImageFilter.BoxBlur(1.5)))
    p = Image.new('RGB', (95, 96), G.mode(old.convert('RGBA'), (124, 280, 134, 292))[:3]); side = old.crop((116, 276, 124, 292)); top = old.crop((132, 268, 172, 273)); foot = old.crop((160, 356, 186, 364)); foot.paste(p.getpixel((40, 40)), (0, 0, 26, 3))
    for y in range(0, 96, 16): p.paste(side, (0, y)); p.paste(side.transpose(Image.FLIP_LEFT_RIGHT), (87, y))
    for x in range(8, 87, 26): p.paste(foot.crop((0, 0, min(26, 87 - x), 8)), (x, 88))
    for x in range(3, 92, 40): p.paste(top.crop((0, 0, min(40, 92 - x), 5)), (x, 0))
    ImageDraw.Draw(p).rectangle((0, 0, 94, 95), None, (118, 86, 72))
    c = Image.new('RGB', (95 * 4, 96 * 4)); d = ImageDraw.Draw(c); m = Image.new('L', c.size); ImageDraw.Draw(m).ellipse((46, 54, 334, 326), 255); c.paste((92, 62, 50), (0, 0) + c.size); d.ellipse((54, 62, 326, 318), (72, 32, 28)); p.paste(c.resize(p.size, Image.LANCZOS), (0, 0), m.resize(p.size, Image.LANCZOS))
    seal = old.crop((126, 273, 184, 283)); p.paste(seal, (10, 5)); p.paste(seal.crop((0, 0, 10, 10)), (74, 5)); im.paste(p, (116, 268))
    for t, box, c, lo in (('Sakura', (104, 288, 222, 330), (226, 164, 166), (196, 128, 134)), ('Wars', (118, 322, 212, 362), (170, 146, 146), (128, 104, 104))):
        m = P3.fitted(t, box); im.alpha_composite(P3.flat(P3.down(P3.grow(m, 2)), (48, 28, 24))); g = np.zeros((480, 640, 4), 'u1'); g[..., :3] = np.linspace(c, lo, box[3] - box[1])[(np.arange(480) - box[1]).clip(0, box[3] - box[1] - 1)][:, None]; g[..., 3] = np.asarray(P3.down(m)); im.alpha_composite(Image.fromarray(g))


# --- plan of the Soubu, status boards of the machines ----------------------------------------------------------------------------
@functools.partial(T.__setitem__, CG % '51ba008')
def _(im):
    for r, t, z in ((196, 56, 446, 84), 'Snake-Type Spiricle Armor', 19), ((250, 84, 390, 109), 'Name: Soubu', 18), ((172, 406, 232, 419), 'Front View', 11), ((385, 279, 435, 290), 'Left View', 10), ((508, 279, 560, 290), 'Rear View', 10), ((385, 405, 437, 417), 'Top View', 10), ((486, 405, 582, 417), 'Left Arm and Sword', 9):
        fill(im, r, lambda a: a[..., 1] > 98, 2); L = Image.new('RGBA', im.size, (95, 225, 175, 0)); word(L, r, t, (95, 225, 175), size=z, font=B if z > 15 else R); im.alpha_composite(P3.flat(P3.soft(L.getchannel('A'), 2, .7), (60, 180, 130))); im.alpha_composite(L)


NAMES = ['Ogami', 'Sakura', 'Sumire', 'Maria', 'Kanna', 'Erica', 'Glycine', 'Coquelicot', 'Lobelia', 'Hanabi']
def board(y, xs, types, w, ink, steps=1):
    """xs = places of the names, on a grid of 8 pixels; types = places of the names of the machines; steps = coarser greys for the picture without room"""
    def op(im):
        old = im.copy()
        for x, t in xs: im.paste(im.crop((x - 1, y - 9, x + w, y - 2)), (x - 1, y - 1)); letter(im, (x, y - 2, x + 31, y + 7), t, [(ink,) * 3], 7, font=B, align='l')
        for r, t in types: im.paste(G.mode(im, r), r); word(im, (r[0], r[1] + 2, r[0] + 46, r[1] + (26 if '\n' in t else 14)), t, WHITE, font=S, size=11, align='l', lead=.95)
        a = np.array(im); k = np.asarray(old) != a; k[..., 3] = False; a[k] = a[k] // steps * steps; return Image.fromarray(a)
    return op


T[CG % '5f39008'] = board(58, list(zip((98, 147, 193, 242, 291, 355, 401, 449, 498, 546), NAMES)), [((49, 98, 71, 159), 'Koubu\nType 2'), ((307, 98, 323, 159), 'Koubu-F2')], 33, 238, 48)
for n, xs, r in (0, zip((178, 227), NAMES), ((129, 146, 151, 196), 'Koubu\nType 2')), (1, zip((17, 66, 115, 179, 225), NAMES[2:]), ((132, 146, 147, 196), 'Koubu-F2')), (2, zip((17, 66, 114), NAMES[7:]), None): T[P + 'G03/E/FXI3C00_05.BT1@54#%d' % n] = board(106, list(xs), [r] if r else [], 29, 190)
