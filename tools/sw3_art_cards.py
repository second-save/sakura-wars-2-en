"""Battle cards of the units: name, machine, special attack; full names in the attack cut-ins. Places of the pieces: docs/formats-sw3.md"""
from sw3_gfx import *

BACK, INK, BLACK = (0, 0, 0, 136), (238, 238, 238), (0, 0, 0)
NAME, MACHINE = [(0, 0, 96, 24)], [(0, 24, 112, 48)]
MOVE = [(112, 24, 128, 48), (0, 48, 64, 72), (0, 72, 64, 96), (0, 96, 64, 120)]


def strip(im, cuts, t, top=20, **k):
    """t drawn once at the size it has on the screen, then cut into its pieces of the sheet"""
    w = sum(c[2] - c[0] for c in cuts); h = cuts[0][3] - cuts[0][1]; s = Image.new('RGBA', (w, h), BACK); x = 0
    z = next(z for z in range(top, 5, -1) if G.lines(t, K, z, 0, 1)[2] <= w - 6)
    dark = s.copy(); word(dark, (5, 2, w - 1, h + 1), t, BLACK, font=K, size=z, **k); s = Image.blend(s, dark, .6)       # soft shadow as in the original
    word(s, (3, 0, w - 3, h - 1), t, INK, font=K, size=z, **k)
    for c in cuts: im.paste(s.crop((x, 0, x + c[2] - c[0], h)), c[:2]); x += c[2] - c[0]


def card(name, machine, move='None'):
    def op(im): strip(im, NAME, name); strip(im, MACHINE, machine); strip(im, MOVE, move, align='l')
    return op


def ogami(machine):
    def op(im): strip(im, [(0, 80, 96, 104)], 'Ogami'); strip(im, [(0, 104, 112, 128)], machine)
    return op


def moves(*names):
    """left half shared by all moves, right half one row each"""
    def op(im):
        strip(im, [(0, 0, 104, 24)], 'Wolf-Tiger Strike:', 14, align='r')
        for i, t in enumerate(names, 1): strip(im, [(0, i * 24, 104, i * 24 + 24)], t, 14, align='l')
    return op


def full(t):
    def op(im): strip(im, [(0, y, 128, y + 32) for y in (0, 32, 64)], '  ' + t, 25, align='l')
    return op


KF, KF2 = 'Koubu-F', 'Koubu-F2'
for disc, g, L in (
    ('s3d1', 1, {'3590#0': ogami(KF), '3590#1': moves('Bladeflash', 'Whirlwind', 'Flawless'),
        '13610#0': card('Erica', KF, 'Sacré des Lumières'), '23690#0': card('Glycine', KF, 'Grosse Vague'),
        '33710#0': card('Blanche', 'Pawn'), '3b758#0': card('Jaune', 'Pawn'), '3b758#1': card('Verte', 'Pawn'),
        '4b7d8#0': card('Ciseaux', 'Prélude', 'Gigantesque Ciseaux'), '66350#0': card('Police Car', 'Special Vehicle'),
        '6e398#0': card('Tsitroën', 'Passenger Car'), '763e0#0': card('Mercedeso', 'Imported Car')}),
    ('s3d1', 2, {'33da8#0': card('Coquelicot', KF, 'Magique Bonbon'), '5bef0#0': card('Python', 'Berceuse', 'Le Chant de la Terre')}),
    ('s3d1', 3, {'43e28#0': card('Grise', 'Pawn'), '5bef0#0': card('Léon', 'Marche', 'Royale Rage'), '76a68#0': card('Secret Cargo', 'Terrain')}),
    ('s3d1', 4, {'458f4#0': card('Lobelia', KF, 'Fiamma Unghia'), '6da3c#0': card('Bleu', 'Pawn'), '7dabc#0': card('Rouge', 'Pawn'),
        '8db3c#0': card('Nadel', 'Nocturne', 'Les Fleurs du Mal'), 'c879c#0': card('Battle Hammer', 'Weapon'), 'd07e4#0': card('Priceless Art', 'Terrain')}),
    ('s3d1', 5, {'744c4#0': card('Iron Fence', 'Terrain')}),
    ('s3d1', 6, {'54a8c#0': card('Hanabi', KF, 'Golden Boughs, Jade Leaves'), '64b0c#0': card('Corbeau', 'Sérénade', 'Les Destinées')}),
    ('s3d1', 18, {'730#0': card('Ogami', KF2, 'Wolf-Tiger Strike: Lightning')}),
    ('s3d2', 7, {'645bc#0': card('Orange', 'Pawn')}),
    ('s3d2', 8, {'8f9fc#0': card('Blanche II', 'Pawn II'), '97a44#0': card('Jaune II', 'Pawn II')}),
    ('s3d2', 9, {'5e50#0': ogami(KF2), '5e50#1': moves('Lightning', 'Peerless', 'Ironclad', 'Earthshaker'),
        '15ed0#0': card('Erica', KF2, 'Grâce au Ciel'), '25f50#0': card('Glycine', KF2, 'Furie Neptune'), '35fd0#0': card('Coquelicot', KF2, 'Magique Petit Chat'),
        '46050#0': card('Lobelia', KF2, 'Demone Falce'), '560d0#0': card('Hanabi', KF2, 'Falling Blossoms, Crying Birds'),
        '90d48#0': card('Grise II', 'Pawn II'), '98d90#0': card('Bleu II', 'Pawn II'), 'a0dd8#0': card('Rouge II', 'Pawn II')}),
    ('s3d2', 10, {'758b4#0': card('Orange II', 'Pawn II'), '85944#0': card('Verte II', 'Pawn II')}),
    ('s3d2', 11, {'654a0#0': card('Calmare', 'Symphonie', 'Châtiment de Dieu')}),
    ('s3d3', 13, {'642e4#0': card('Avalanche', 'Calamité'), '6c32c#0': card('Thor', 'Calamité')}),
    ('s3d3', 14, {'6ca54#0': card('Typhon', 'Calamité'), '7cae4#0': card('Boulder', 'Terrain'), '84b2c#0': card('Tree Gate', 'Terrain')}),
    ('s3d3', 15, {'7cae4#0': card('Monster Plant', 'Terrain'), '84b2c#0': card('Tree Gate', 'Terrain')}),
    ('s3d3', 16, {'7d578#0': card('Salut', 'Aubade', 'Le Roi des Mouches'), 'a2be8#0': card('Dernier', 'Dernier')}),
    ('s3d3', 17, {'63f50#0': card('Dernier', 'Dernier', 'Le Crépuscule des Dieux')})):
    for o, op in L.items(): T['%s:SLG/G%02d/CMAP%02d.GRCT@%s' % (disc, g, g, o)] = op

for f, t in {'COQUELICOT_F1_N.BC@d1b70': 'Coquelicot', 'ERICA_F1_N.BC@94a38': 'Erica Fontaine', 'GLYCINE_F1_N.BC@af1fc': 'Glycine Bleumer',
             'HANABI_F1_N.BC@aa120': 'Hanabi Kitaoji', 'LOBELIA_F1_N.BC@ea8dc': 'Lobelia Carlini', 'OGAMI_F1A_N.BC@902cc': 'Ichiro Ogami'}.items():
    T['s3d1:SLG/UNITS/%s#0' % f] = full(t)
