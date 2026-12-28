"""English lettering of the exercise battles' menu and results (Sakura 2, M92VDP1.CMP and M92VDP2.CMP; reached in "A Long Day at the Theater").
M92VDP2: u32 count, (place, size) of six packed parts: 0, 1 palette (u16be 555), 2, 3 cells of the menu and of the results (32 x 32 tile * 2), 4, 5 their tiles; screens of 320 x 448, shown twice as wide.
sw2_sim.py -> work/sim_gfx.png"""
import os, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c, sw1_gfx as G
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = 'Beginner', 'Intermediate', 'Advanced', 'Special'
RANKS = '1st', '2nd', '3rd'
DANS = ['Master'] * 2 + ['%dth Dan' % n for n in (6, 7, 8, 9)] * 2 + ['1st Dan', '2nd Dan', '3rd Dan', '4th Dan', '5th Dan'] * 2


def mask(w, h, t, big, font=G.S, align='c'):
    """coverage 0..1 of t in w x h, squeezed when it is wider"""
    wide = max(w, int(G.lines(t, font, big, 0, 1.12)[2]) + 2); im = Image.new('RGBA', (wide, h), (0, 0, 0, 255))
    G.text(im, (0, 0, wide, h), t, (255,) * 3, font=font, align=align, size=big, hard=False)
    return np.array(im.convert('L').resize((w, h), Image.LANCZOS)) / 255


def sprite(p, rect, t, big, ink, dark, font=G.S, sample=None):
    """4-bit picture: every row of rect gets its colour at column sample (default: the last one), then t with a shadow"""
    x0, y0, x1, y1 = rect; r = p[y0:y1, x0:x1]; r[:] = np.bincount(r.ravel()).argmax() if sample == 'mode' else p[y0:y1, (x1 - 1 if sample is None else sample)][:, None]
    m = mask(x1 - x0, y1 - y0, t, big, font)
    if dark is not None: r[np.roll(m, (1, 2), (0, 1)) > .5] = dark
    b = r.astype(float); r[:] = np.where(m > .12, np.round(b + (ink - b) * m), r)


def vdp1(d):
    """unpacked M92VDP1.CMP"""
    u = bytearray(d); assert len(u) == 0x98580, hex(len(u))
    def edit(o, w, h, f):
        v = np.frombuffer(bytes(u[o:o + w * h // 2]), 'u1'); p = np.stack([v >> 4, v & 15], 1).reshape(h, w).copy(); f(p); q = p.reshape(-1, 2); u[o:o + w * h // 2] = (q[:, 0] << 4 | q[:, 1]).astype('u1').tobytes()
    for i in range(3):          # number of the level in the title of the results: 8 bits, 63/66 plate, 182 ink
        o = 0x7b080 + i * 1536; bg = 66 if i == 1 else 63; m = mask(48, 32, str(i + 2), 30)
        u[o:o + 1536] = np.round(bg + (182 - bg) * m).astype('u1').tobytes()
    for i, t in enumerate(LEVELS): edit(0x7c280 + i * 0x500, 80, 32, lambda p: (p.__setitem__(slice(None), 15), sprite(p, (2, 0, 78, 32), t, 21, 1, None, G.B)))
    for i, t in enumerate(('Start', 'Data')): edit(0x7d680 + i * 0x680, 80, 40, lambda p: sprite(p, (12, 8, 72, 32), t, 22, 1, None, G.B, 12))
    for i, t in enumerate(DANS): edit(0x7e540 + i * 0xb00, 128, 44, lambda p: sprite(p, (10, 8, 110, 38), t, 26, 15 if i < 2 else 14, 1))
    def points(p): m = mask(32, 22, 'pts', 19, G.C); p[:] = np.where(m > .1, np.round(14 - 13 * m), 0)
    edit(0x8d200, 32, 22, points)          # after the total
    for g in range(3):
        o = 0x8dd80 + g * 0x3800; edit(o, 336, 44, lambda p: sprite(p, (24, 8, 310, 36), 'Start %s Exercise' % LEVELS[g + 1], 25, 15, 2, sample=30))
        for k, t in enumerate(RANKS): edit(o + 0x1d00 + k * 0x900, 96, 48, lambda p: sprite(p, (14, 6 + 2 * k, 76, 37 + 2 * k), t, 28, 15, 3, sample='mode'))
    return bytes(u)


def screen(a, C, ops):
    """a: 448 x 320 colour numbers"""
    im = Image.fromarray(C[a]).resize((640, 448), Image.BICUBIC).convert('RGBA'); hit = np.zeros(a.shape, bool)
    for (x0, y0, x1, y1), src, t, size, ink, light, al in ops:
        z = np.array(im); w = x1 - x0         # the plate behind: this row's colour in a bare stretch, or the commonest colour, or as it is
        if src == 'mode': c, n = np.unique(z[y0:y1, x0:x1].reshape(-1, 4), axis=0, return_counts=True); z[y0:y1, x0:x1] = c[n.argmax()]
        elif src: z[y0:y1, x0:x1] = np.median(z[y0:y1, src[0]:src[1]], 1)[:, None]
        im = Image.fromarray(z)
        m = mask(w, y1 - y0, t, size, G.S if light else G.C, al); z = np.array(im).astype(float)
        for c, q in ((light, np.roll(m, (1, 2), (0, 1))), (ink, m)):
            if c: r = z[y0:y1, x0:x1, :3]; r += (np.array(c) - r) * q[..., None]
        im = Image.fromarray(z.round().astype('u1')); hit[y0:y1, x0 // 2:(x1 + 1) // 2] = True
    new = np.array(im.convert('RGB').resize((320, 448), Image.BOX)).astype(int); out = a.copy(); P = C.astype(int)
    out[hit] = ((new[hit][:, None] - P) ** 2).sum(-1)[:, 1:].argmin(-1) + 1         # colour 0 is see-through
    return out


BROWN, PALE, GREY, WHITE, LED = (100, 74, 50), (232, 200, 168), (72, 78, 82), (255, 255, 255), (232, 90, 24)
MENU = [((92, 34, 552, 64), (84, 92), 'Imperial Combat Revue: Combat Exercise', 25, BROWN, PALE, 'c'), ((250, 86, 530, 118), (246, 270), 'Start Beginner Exercise', 25, GREY, (176, 184, 188), 'c')] + \
       [((224, y, 288, y + 28), 'mode', t, 26, GREY, (176, 184, 188), 'c') for y, t in zip((149, 200, 250), RANKS)] + [((402, y, 434, y + 28), 'mode', 'pts', 22, LED, None, 'c') for y in (149, 200, 250)]
RESULT = [((66, 34, 574, 64), (110, 140), '', 25, BROWN, PALE, 'c')] + [(r, None, t, 26, BROWN, PALE, al) for r, t, al in (((76, 34, 148, 64), 'Level', 'r'), ((150, 34, 190, 64), '1', 'c'), ((204, 34, 480, 64), 'Battle Results', 'l'))] + \
         [((36, y, 138, y + 26), 'mode', t, 21, WHITE, None, 'c') for y, t in zip((83, 115, 147, 179, 211), ('Survivors', 'Destroyed', 'Damage Dealt', 'Damage Taken', 'Ally Moves'))] + [((38, 259, 138, 288), 'mode', 'Total', 23, WHITE, None, 'c')]


# lines of the two directories (M91, M93), 176 x 28 pictures from 0x28380 on, 0xa00 apart; the first five are buttons
WHO = 'Ogami Sakura Sumire Maria Kanna Iris Kohran'.split()
FULL = {'Sakura': 'Sakura Shinguji', 'Sumire': 'Sumire Kanzaki', 'Maria': 'Maria Tachibana', 'Kanna': 'Kanna Kirishima', 'Iris': 'Iris', 'Kohran': 'Kohran Li', 'Orihime': 'Orihime Soletta', 'Leni': 'Leni Milchstrasse'}
SPECIAL = ['One Arrow, Heaven and Earth', 'Cherry Blossoms in the Mist', 'Pikovaya Dama', 'Sanchin Tensho', 'Iris Petit Jean-Paul', 'Mahjong Robo', 'Quattro Stagioni', 'Das Rheingold', 'Three Blades Make a Tiger',
           'All Flowers Abloom', 'Troitsa', 'Rohai Godan', 'Iris Boite de Secours', 'Ball Lightning Robo', 'Il Flauto Magico', 'Die Walkure', 'Sirius Transformed', 'Cherry Blossoms in Full Glory', 'Shchelkunchik', 'Thirty-Six Palms',
           'Iris Grand Jean-Paul', 'Sacred Beast Robo Kai', 'Viaggio Rose', 'Siegfried', "Fierce God's Heaven-Rending Kill", 'Twin Crimson Fire Wheels', 'Ten Waves of Snow Blossoms', 'Dance of the Radiant Arrows', 'Nine-Seal Mandala', 'Demon Stars',
           'Cherry Blossom Burst', 'Waxwing Dance', 'Flying Dragon Dance', 'Undying Phoenix Dance']
ARMOR = ['Koubu Kai (I)', 'Eisenkleid', 'Tenbu', 'Koubu Kai (II)', 'Black Demon Society'] + ["Koubu Kai: " + w for w in WHO] + ["Tenbu: " + w for w in WHO + ['Orihime', 'Leni']] + \
        ['Eisenkleid: Orihime', 'Eisenkleid: Leni', 'Koubu Kai: Orihime', 'Koubu Kai: Leni', 'Dainichi Sword: Kongo', 'Goko: Kasha', 'Houkei: Suiko', 'Chiken: Mokujiki', 'Hachiyou: Tsuchigumo', 'Yami Kamui: Oni-Oh'] + SPECIAL
TEAM = ['Team Attacks', 'Heroine Team Attacks'] + ARMOR[2:5] + [FULL[w] for w in 'Sakura Sumire Maria Kanna Iris Kohran Orihime Leni Kanna Sumire Maria Sakura Iris Kohran Orihime Leni'.split()] + \
       ['Heavenly Cherry Blossom Dance', 'Purple Sage Iris', 'Mernyi Tanets', 'Seienchin', 'Iris Adulte', "Blazing Red Dragon's Soaring Bite", 'Canzone', 'Gotterdammerung',
        'The Two of Us... in Cherry Pink', 'Our Love Is Forever', 'Serenada for a Sleepless Night', 'Pure of Heart', "Je t'aime, Mon Amour", 'Wo Ai Ni', 'Sinfonia', 'Erlosung'] + SPECIAL[6:]
DIRECTORY = {'M91': (ARMOR, 'Spiricle Armor Directory'), 'M93': (TEAM, 'Team Attack Directory')}


def colours(b): p = np.frombuffer(b, '>u2').astype(int); return np.stack([(p & 31) * 8, (p >> 5 & 31) * 8, (p >> 10 & 31) * 8], -1).astype('u1')


def directory(name, d, col):
    """unpacked M91VDP1.CMP or M93VDP1.CMP; col: its COL.BIN"""
    u = bytearray(d); L = DIRECTORY[name][0]; assert len(L) == 65
    for i, t in enumerate(L):
        o = 0x28380 + i * 0xa00; v = np.frombuffer(bytes(u[o:o + 2464]), 'u1'); p = np.stack([v >> 4, v & 15], 1).reshape(28, 176).copy(); w = 152 if i < 5 else 176
        z = p[2:26, 8:166] if i < 5 else p[2:26]; z[(z != 0) & (z != 15) if i < 5 else ...] = 13        # not the buttons' corners
        r = p[2:25, 4:w - 4]; m = mask(w - 8, 23, t, 21); r[:] = np.where(m > .05, np.round(13 + (1 - 13) * m), r); q = p.reshape(-1, 2); u[o:o + 2464] = (q[:, 0] << 4 | q[:, 1]).astype('u1').tobytes()
    o, C = 0x59480, colours(col)[:256]; a = np.frombuffer(bytes(u[o:o + 7360]), 'u1').reshape(92, 80).copy()         # card of an entry not seen yet
    z = C[a].astype(float); z[13:79, :76] = np.median(z[:, :3].reshape(-1, 3), 0); m = mask(72, 66, 'Details\nUnknown', 19); z[13:79, 2:74] += (np.array(BROWN) - z[13:79, 2:74]) * m[..., None]
    a[13:79, :76] = ((z[13:79, :76, None] - C.astype(int)) ** 2).sum(-1)[..., 1:].argmin(-1) + 1; u[o:o + 7360] = a.tobytes()
    return bytes(u)


def parts(d): n = struct.unpack_from('<I', d)[0]; assert n in (3, 6); H = struct.unpack_from('<%dI' % (1 + 2 * n), d); return [(o, n, s8c.unpack(d[o:o + n + 8])) for o, n in zip(H[1::2], H[2::2])]


def vdp2(name, d):
    """whole M91VDP2.CMP, M92VDP2.CMP or M93VDP2.CMP (91, 93: palette, cells, tiles of one screen); it keeps its number of sectors"""
    P = parts(d); C = colours(P[0][2]); o = bytearray(d)
    for cells, tiles, form, ops in ((1, 2, '>u4', [((48, 42, 272, 88), 'mode', '', 24, BROWN, PALE, 'c'), ((56, 42, 262, 88), None, DIRECTORY[name][1], 24, BROWN, PALE, 'c')]),) if name != 'M92' else ((2, 4, '>u4', MENU), (3, 5, '>u2', RESULT)):
        n = np.frombuffer(P[cells][2], form).astype(int) // 2; t = np.frombuffer(P[tiles][2], 'u1').reshape(-1, 32, 32).copy()
        a = np.concatenate([np.concatenate(t[n[r * 10:r * 10 + 10]], 1) for r in range(14)]); b = screen(a, C, ops)
        for k, i in enumerate(n[:140]):
            y, x = k // 10 * 32, k % 10 * 32; z = b[y:y + 32, x:x + 32]
            if (z != a[y:y + 32, x:x + 32]).any(): assert (n == i).sum() == 1, ('shared tile', cells, k); t[i] = z
        at, size, _ = P[tiles]; q = s8c.pack(t.tobytes(), d[at:at + 8]); room = (P[tiles + 1][0] if tiles + 1 < len(P) else len(d) + 2047 & ~2047) - at         # the last part may fill its sector
        assert len(q) <= room, ('too long', len(q), room); o[at:at + room] = q.ljust(min(room, len(d) - at), b'\0'); struct.pack_into('<I', o, 8 + 8 * tiles, len(q))
    return bytes(o)


if __name__ == '__main__':
    S = ROOT + '/work/s2d1/SAKURA2/M92VDP'; u = np.frombuffer(vdp1(s8c.unpack(open(S + '1.CMP', 'rb').read())), 'u1'); q = np.stack([u >> 4, u & 15], 1).ravel() * 17
    s = Image.new('RGB', (1290, 900), (0, 90, 0)); put = lambda o, w, h, x, y: s.paste(Image.fromarray(q[o * 2:o * 2 + w * h].reshape(h, w)), (x, y))
    d = vdp2('M92', open(S + '2.CMP', 'rb').read()); P = parts(d); C = colours(P[0][2])
    for i, (c, t, f) in enumerate(((2, 4, '>u4'), (3, 5, '>u2'))):
        n = np.frombuffer(P[c][2], f).astype(int) // 2; t = np.frombuffer(P[t][2], 'u1').reshape(-1, 32, 32); s.paste(Image.fromarray(C[np.concatenate([np.concatenate(t[n[r * 10:r * 10 + 10]], 1) for r in range(14)])]).resize((640, 448)), (i * 645, 0))
    for i in range(3): s.paste(Image.fromarray(255 - u[0x7b080 + i * 1536:][:1536].reshape(32, 48)), (i * 52, 455))
    for i in range(4): put(0x7c280 + i * 0x500, 80, 32, 170 + i * 84, 455)
    for i in range(2): put(0x7d680 + i * 0x680, 80, 40, 520 + i * 84, 455)
    for i in range(20): put(0x7e540 + i * 0xb00, 128, 44, i % 9 * 134, 505 + i // 9 * 48)
    for g in range(3):
        put(0x8dd80 + g * 0x3800, 336, 44, 0, 660 + g * 52)
        for k in range(3): put(0x8dd80 + g * 0x3800 + 0x1d00 + k * 0x900, 96, 48, 350 + k * 100, 660 + g * 52)
    put(0x8d200, 32, 22, 700, 455); s.save(ROOT + '/work/sim_gfx.png'); s = Image.new('RGB', (1290, 1250), (0, 90, 0))
    for j, n in enumerate(DIRECTORY):
        f = ROOT + '/work/s2d1/SAKURA2/' + n; P = parts(vdp2(n, open(f + 'VDP2.CMP', 'rb').read())); k = np.frombuffer(P[1][2], '>u4').astype(int) // 2; t = np.frombuffer(P[2][2], 'u1').reshape(-1, 32, 32)
        s.paste(Image.fromarray(colours(P[0][2])[np.concatenate([np.concatenate(t[k[r * 10:r * 10 + 10]], 1) for r in range(14)])]).resize((640, 448)), (j * 645, 0)); col = open(f + 'COL.BIN', 'rb').read()
        u = np.frombuffer(directory(n, s8c.unpack(open(f + 'VDP1.CMP', 'rb').read()), col), 'u1'); s.paste(Image.fromarray(colours(col)[u[0x59480:0x59480 + 7360]].reshape(92, 80, 3)), (j * 645 + 400, 150))
        for i in range(65): v = u[0x28380 + i * 0xa00:][:2464]; s.paste(Image.fromarray((np.stack([v >> 4, v & 15], 1) * 17).reshape(28, 176)), (j * 645 + i % 3 * 200, 455 + i // 3 * 34))
    s.save(ROOT + '/work/sim_dir.png')
