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
        letter(L, (4 if a == 'l' else 3, -1, w - 4, h - 1), t, [(238,) * 3], z, font=K, align='l' if a == 'l' else 'c')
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
                       ('SAKURA', 'Sakura', 'Cherry Blossoms in Glory'), ('SUMIRE', 'Sumire', 'Dance of One Breath')):
    n = f != 'SUMIRE'; card('UNITS/%s_S.GRCT@%s' % (f, '1498' if f == 'IRIS' else '1534'), (n, [(88, 24, 40), (96, 72, 32)], 'Soubu'), (n, [(0, 0, 128), (0, 24, 80)], 'Ogami & ' + short), (n, [(0, 48, 128), (0, 72, 96)], STRIKE + move, LONG))

MASK = [(80, 48, 48), (96, 96, 24)], [(0, 0, 128)], [(0, 24, 128), (0, 48, 80)], [(0, 72, 128), (0, 96, 96)]
ONI = [(64, 0, 64)], [(64, 24, 64), (0, 72, 96)], [(64, 48, 64), (0, 96, 112)], [(96, 72, 32), (112, 96, 16)]
THING = [(0, 96, 72)], [(64, 0, 64), (64, 24, 64), (64, 48, 64), (0, 72, 16)], [(16, 72, 112)], [(72, 96, 48)]
CAR = THING[0], THING[2], THING[1], THING[3]
SHIP = [(0, 96, 72)], [(0, 0, 128), (0, 48, 80)], [(0, 24, 128), (0, 72, 80)], [(72, 96, 48)]
NAGA = [(80, 24, 48), (96, 96, 24)], [(0, 0, 128), (0, 24, 80)], [(0, 48, 128)], [(0, 72, 128), (0, 96, 96)]
OLD = 'Eternally Unchanging: '
for g, at, form, *texts in ((2, '65854', MASK, 'Shikami', '? ? ?', 'Demon Automaton Shikami', OLD + 'Wrath of the Earth God'), (3, 'a07a4', MASK, 'Hakushiki', '? ? ?', 'Demon Automaton Hakushiki', OLD + 'Warning of the Heaven God'),
        (2, '7190c', ONI, 'Green Oni', 'Oni Shikigami "Green"', 'Demon Automaton Steam Oni'), (2, '79954', ONI, 'Red Oni', 'Oni Shikigami "Red"', 'Demon Automaton Steam Oni'), (2, '8199c', ONI, 'Blue Oni', 'Oni Shikigami "Blue"', 'Demon Automaton Steam Oni'),
        (2, '899e4', THING, 'Crimson Lotus', 'Bell Shikigami "Crimson Lotus"', 'Weapon'), (2, '91a2c', THING, 'Iron Fence', 'Hanayashiki Central Fence', 'Terrain'), (3, '80684', THING, 'Gold Barrier', 'Gold Barrier', 'Terrain'), (3, '886cc', THING, 'Cursed Bow', 'Drum Shikigami "Cursed Bow"', 'Weapon'),
        (5, 'd088', THING, 'Feather Robe', 'Feather Robe', 'Weapon'), (5, '150d0', THING, 'Robe', 'Feather Robe', 'Weapon'), (3, '90714', CAR, 'Car', 'Passenger Car', 'Kanzaki Motors'), (3, '9875c', CAR, 'Bus', 'City Bus', 'Grand Imperial Transit'),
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


# --- opening of the first battle: brush title in one column --------------------------------------------------------------------
def column(box, t, ink, size):
    def op(im): bg = G.mode(im, (0, 0, 9, 9)); im.paste(bg, box); word(im, box, t, ink, font=K, size=size, rot=270)
    return op


T[P + 'G01/E/EV01001EFF00.BT1@984#0'] = column((92, 8, 164, 248), 'Sakura Wars 4', WHITE, 40)
T[P + 'G01/E/EV01001EFF00.BT1@20aec#0'] = column((92, 4, 164, 252), '~ Fall in Love, Maiden ~', WHITE, 28)

# --- cards of CG_ALL1.DAT ---------------------------------------------------------------------------------------------------------
import sw3_art_titles as P3, sw4_art_system as P4       # logos of the title screens
CG = 's4:ADVDATA/CG_ALL1.DAT@%s#0'
T[CG % '4904008'] = column((280, 100, 360, 330), 'Fall in Love, Maiden', BLACK, 30)


def end(y):
    def op(im): im.paste(WHITE + (255,), (480, y, 636, y + 100)); word(im, (470, y, 626, y + 96), 'The End', BLACK, font=K, size=44, align='r')
    return op


T[CG % '1f90808'], T[CG % '4754008'] = end(300), end(332)


@functools.partial(T.__setitem__, CG % '4710808')
def _(im):
    r = 520, 364, 616, 446; a = np.asarray(im.crop(r).convert('RGB')).astype(int); pink = (a[..., 0] > 205) & (a[..., 0] - a[..., 1] > 55) & (a[..., 2] - a[..., 1] > 8) & (a[..., 2] > 110)
    k = P3.wide(pink, 7); fill(im, r, lambda _: k, 1); word(im, (500, 372, 636, 440), 'The End', [(255, 150, 185), (255, 96, 148)], (72, 48, 58), 2.2, font=K, size=40)


T[CG % '46cb808'] = P4.logo((.3265, 428.2, .302, 344.82))


# --- sepia cards of the four games in the staff roll ---------------------------------------------------------------------------
def sepia(L):
    a = np.asarray(L).astype(float); c = a[..., :3]; g = c @ (.3, .59, .11); return Image.fromarray(np.dstack([(c * .35 + g[..., None] * .62 + (30, 24, 24)).clip(0, 255), a[..., 3]]).astype('u1'))


def old_logo(M, layer, mask, grow=1):
    """Japanese letters (mask) of a logo filled up, English layer over it; both as on the title screen, moved by M"""
    def op(im):
        m = np.asarray(P3.mapped(P3.flat(mask(), WHITE), M, im.size))[..., 3] > 60; fill(im, (0, 0) + im.size, lambda _: m, grow); im.alpha_composite(sepia(P3.mapped(layer(), M, im.size)))
    return op


def no_subtitle(): L = P4.letters().copy(); clear(L, (0, 284, 640, 480)); return L


T[CG % '7074808'] = old_logo((.437, 333.15, .434, 222.45), no_subtitle, P4.japanese)
