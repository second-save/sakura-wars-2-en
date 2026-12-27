"""English lettering of the Sakura 2 battles: the interface sheet (atlas in every M??VDP1.CMP, tools/sw2_atlas.py) and the machine sheets INFONAME.BIN (text/sw2/infoname.tsv).
sw2_battle.py -> work/atlas/ui.png (before, after), work/atlas/info.png"""
import functools, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c, sw1_gfx as G, sw2_atlas as A
from sw2_gfx import write
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# kind: (background, ink, shadow, biggest size, font, align)
K = {'cmd': (10, 13, None, 23, G.R, 'c'), 'name': (10, 13, None, 24, G.S, 'l'), 'short': (1, 2, None, 23, G.S, 'c'), 'win': (1, 2, None, 22, G.R, 'l'), 'head': (1, 2, None, 17, G.C, 'c'),
     'plate': (10, 13, None, 21, G.R, 'c'), 'attack': (10, 13, None, 21, G.R, 'l'),
     'mod': (10, 13, None, 18, G.C, 'c'), 'dark': (10, 2, None, 18, G.C, 'c'), 'seal': (9, 14, None, 18, G.C, 'c'), 'one': (1, 2, 14, 24, G.B, 'c')}
UI = [('win', 6, 128, 76, 4, '')] + [('cmd', x, y, 64, 32, t) for x, y, t in ((576, 260, 'Team'), (640, 268, 'Special'), (704, 272, 'Attack'), (768, 272, 'Heal'), (880, 256, 'Move'), (496, 288, 'Defend'), (560, 292, 'Order'), (624, 300, 'Info'),
          (688, 304, 'End'), (752, 304, 'Call'), (864, 288, 'Up'), (944, 276, 'Charge'), (928, 308, 'Orders'), (496, 320, 'Cover'), (864, 320, 'Undo'), (512, 448, 'Suspend'))] + \
     [('name', *r, t) for r, t in (((0, 64, 320, 32), 'Leni Milchstrasse'), ((320, 16, 160, 32), 'Kanna Kirishima'), ((320, 48, 128, 32), 'Ichiro Ogami'), ((320, 96, 96, 32), 'Kohran Li'), ((288, 128, 208, 32), 'Orihime Soletta'),
          ((256, 428, 240, 32), 'Maria Tachibana'), ((0, 444, 192, 32), 'Sakura Shinguji'), ((848, 0, 160, 32), 'Sumire Kanzaki'), ((512, 48, 128, 32), 'Iris'))] + \
     [('short', x, y, 92, 30, t) for x, y, t in ((610, 148, 'Ogami'), (514, 176, 'Maria'), (610, 180, 'Iris'), (706, 160, 'Sakura'), (706, 192, 'Kohran'), (802, 160, 'Sumire'), (802, 192, 'Orihime'), (898, 176, 'Kanna'), (498, 208, 'Leni'))] + \
     [('win', *r, t) for r, t in (((8, 19, 59, 32), 'Heal'), ((244, 28, 76, 27), 'Special:'), ((8, 137, 59, 34), 'HP'), ((8, 197, 59, 32), 'Spirit'), ((262, 402, 100, 26), 'Machine:'))] + \
     [('head', *r, t) for r, t in (((544, 4, 116, 27), "Captain's Orders"), ((276, 139, 12, 20), ''), ((0, 327, 38, 27), 'Armor'), ((50, 327, 48, 27), 'Pilot'), ((114, 327, 48, 27), 'Trust'), ((177, 327, 46, 27), 'Capt.'), ((245, 327, 28, 27), 'All'),
          ((246, 165, 27, 28), 'Atk'), ((246, 196, 27, 28), 'Def'), ((246, 228, 27, 28), 'Mov'))] + \
     [('mod', x, 366, 32, 28, t) for x, t in ((48, 'Mov'), (128, 'Atk'), (208, 'Def'))] + [('mod', 561, 361, 26, 26, 'Def')] + \
     [('mod', x, y, 48, 32, t) for x, y, t in ((609, 332, 'Wind'), (656, 336, 'Forest'), (704, 336, 'Fire'), (752, 336, 'Mountain'))] + \
     [('dark', x, y, 31, 30, t) for x, y, t in ((481, 353, 'Atk'), (512, 353, 'Def'), (960, 341, 'Mov'))] + \
     [('seal', x, y, 37, 34, t) for x, y, t in ((450, 74, 'Forest'), (754, 73, 'Mountain'), (754, 234, 'Wind'), (898, 218, 'Fire'))] + \
     [('one', 13, 402, 194, 34, '')] + [('one', x - 14, 403, 28, 34, t) for x, t in zip((29, 62, 94, 126, 156, 189), 'MADIES')]

# colours of the metal palette (kinds with background 1 or 9), read off the screen: 1 navy, 2 white, 14 black
METAL = np.array([(999, 999, 999), (24, 24, 57), (255, 255, 255), (206, 214, 206), (214, 206, 181), (206, 198, 181), (173, 173, 165), (173, 165, 140), (132, 148, 156), (148, 148, 132), (107, 99, 90), (57, 57, 57), (66, 57, 33), (24, 33, 24), (0, 0, 0)])


def letters(p, kind, x, y, w, h, t):
    bg, ink, dark, big, font, al = K[kind]; p[y:y + h, x:x + w] = bg; full = w; w = w * 7 // 5 if t == 'Mountain' else w       # drawn wide, then squeezed to the height of its neighbours
    if bg < 10:
        im = Image.new('RGBA', (w, h), tuple(int(c) for c in METAL[bg]) + (255,)); m = 3 if al == 'l' else 1 if w > 40 else 0
        size = lambda z: next(z for z in range(z, 5, -1) if G.lines(t, font, z, 1 if dark else 0, 1.12)[2] <= w - 2 * m)
        if t: G.text(im, (m, 1, w - m, h), t, tuple(int(c) for c in METAL[ink]), font=font, align=al, size=size(big), hard=False, **({'stroke': tuple(int(c) for c in METAL[dark]), 'sw': 1} if dark else {}))
        im = im.resize((full, h), Image.LANCZOS); p[y:y + h, x:x + full] = ((np.array(im)[:, :, None, :3].astype(int) - METAL) ** 2).sum(-1).argmin(-1); return
    im = Image.new('RGBA', (w, h), (bg * 17,) * 3 + (255,)); m = 3 if al == 'l' else 1 if w > 40 else 0
    if t: write(im, (m, 1, w - m, h), t, ink * 17, big, font, al, **({'stroke': (dark * 17,) * 3, 'sw': 1} if dark else {}))
    a = np.array(im.convert('L').resize((full, h), Image.LANCZOS)).astype(int) // 17
    if bg == 10 and kind != 'dark': a = a.clip(10)
    if kind == 'dark': a = np.where(a < 6, 2, np.where(a < 10, 11, a))
    if bg == 10 and kind != 'dark': assert a.min() >= 10        # 10-13 is the navy to white ramp; 2-9 are other colours
    p[y:y + h, x:x + full] = a


def ui(u):
    """the interface atlas in English"""
    p = A.read(u).copy(); p[284:306, 416:442] = np.repeat(p[284:306, 414:416][:, :1], 26, 1)      # 番 after the turn number goes
    for r in UI: letters(p, *r)
    return A.write(u, p)


def vdp1(d):
    """unpacked M??VDP1.CMP: the atlas inside is packed again in its own room"""
    for i, n, u in A.members(d):
        p = A.read(u)
        if p.shape == (512, 1024) and (p[:32, 856:1000] == 10).mean() > .5:         # the light plate behind Sumire's name
            q = s8c.pack(ui(u), d[i:i + 64]); room = n
            while i + room < len(d) and room < n + 0x2000 and d[i + room] == 0: room += 1
            assert len(q) <= room, (hex(len(q)), hex(room)); return d[:i] + q.ljust(max(n, len(q)), b'\0') + d[i + max(n, len(q)):]
    return None


@functools.lru_cache(None)
def names():
    return {int(l.split('\t')[0]): [t.replace('\\n', '\n') for t in l.rstrip('\n').split('\t')[1:]] for l in open(ROOT + '/text/sw2/infoname.tsv', encoding='utf-8') if l[0] != '#'}


PLATES = ((0, 128, 124, 30), (0x780, 96, 92, 30), (0xd80, 256, 248, 30))      # offset, row, width used, height


def info(d):
    """INFONAME.BIN: packed members on 2048-byte marks, {place: unpacked English}"""
    o, M = 0, []
    while o < len(d):
        if s8c.head(d[o:o + 64]):
            u, n = s8c.unpack(d[o:], True); M.append((o, u)); o += -(-n // 2048) * 2048
        else: o += 2048
    N = {M[k][1][:0x1d80]: t for k, t in names().items()}; out = {}
    for k, (o, u) in enumerate(M):
        assert u[:0x1d80] in N, k; b = bytearray(u)
        for (at, row, w, h), t in zip(PLATES, N[u[:0x1d80]]):
            a = np.frombuffer(bytes(b[at:at + row * h // 2]), np.uint8); a = np.stack([a >> 4, a & 15], 1).reshape(h, row).astype(int)
            letters(a, 'attack' if w > 200 else 'plate', 0, 0, w, h, t); a[:, w:][a[:, w:] > 0] = 10; a = a.reshape(-1, 2); b[at:at + row * h // 2] = (a[:, 0] << 4 | a[:, 1]).astype(np.uint8).tobytes()
        out[o] = bytes(b)
    return out


if __name__ == '__main__':
    import sw2_tab as T
    d = T.load('M00VDP1.CMP'); u = next(u for i, n, u in A.members(d) if i == 0x5f900); e = vdp1(d); v = next(u for i, n, u in A.members(e) if i == 0x5f900)
    Image.fromarray(np.concatenate([np.append(METAL, [(255, 0, 0)], 0)[A.read(x)[:480]].astype(np.uint8) for x in (u, v)])).save('work/atlas/ui.png')
    r = open(ROOT + '/work/s2d1/SAKURA2/INFONAME.BIN', 'rb').read(); im = Image.new('L', (1500, 1100)); x = y = 0
    for o, b in info(r).items():
        for (at, row, w, h), dx in zip(PLATES, (0, 130, 228)):
            a = np.frombuffer(b[at:at + row * h // 2], np.uint8); im.paste(Image.fromarray((np.stack([a >> 4, a & 15], 1).reshape(h, row) * 17).astype(np.uint8)), (x + dx, y))
        y += 32
        if y > 1060: y = 0; x += 490
    im.save('work/atlas/info.png')
