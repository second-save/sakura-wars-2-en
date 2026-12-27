"""Oogami, system pictures: memory card and disc messages, title screen, title cards, "now saving", disc label, diary menus, options, timer plates, map plates.
pictures(read) -> {file name: new bytes}; CLI: check sheets work/ogs/system-*.png (Japanese left, English right)"""
import functools, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import og_adc
from sw3_gfx import B, C, K, R, S, clear, fill, word
from sw3_art_titles import FULL, Z, down, fitted, flat, grow, marble, put, shape, soft, wide

BLACK, WHITE = (0, 0, 0), (255, 255, 255)
NAME, SHOW = 'The Struggles of Ichiro Ogami', 'From the Sakura Wars Revue Show “The Scarlet Lizard”'


def plain(read, f): return Image.fromarray(og_adc.sheets(read(f))[0][1])


def packed(read, f, im):
    """whole picture im (any size) into the file f"""
    d = bytearray(read(f)); t, old = og_adc.sheets(d)[0]; og_adc.encode(d, t, np.asarray(im.convert('RGBA').resize(old.shape[1::-1], Image.LANCZOS))); return bytes(d)


# --- messages -----------------------------------------------------------------------------------------------------------------
OPEN, CHANGE, SHUT = 'Press the Open button, open the disc door,', 'and change the disc.', 'close the disc door.'
CARD, USED = ['Records will be saved to Port', 'in Socket', ','], 'on the memory card inserted there.'
ALL = ['To save everything in the game, please', 'insert a memory card with at least', '36 free blocks.']
BACK = 'To save, put the memory card you used back in'
MSG = {      # file: {group: {frame: text}}; '' = nothing (the line above says it all); a list = parts whose places are in PARTS
    'ERR1': {0: {3: OPEN, 4: CHANGE, 5: 'After replacing Disc 1 with Disc 2,', 6: SHUT, 7: OPEN, 8: CHANGE, 9: 'After replacing Disc 2 with Disc 1,', 10: SHUT,
                 11: 'This is not Disc 2 of\n“%s.”' % NAME, 12: OPEN, 13: CHANGE, 14: 'After inserting Disc 2,', 15: SHUT, 16: 'This is not Disc 1 of\n“%s.”' % NAME, 17: OPEN, 18: CHANGE, 19: 'After inserting Disc 1,', 20: SHUT}},
    'ERR2': {0: {3: 'The memory card is not ready.', 4: 'If you start the game now, your file', 5: 'cannot be saved.', 6: ALL[0], 7: ALL[1], 8: ALL[2], 9: CARD, 10: USED, 11: 'Do not insert or remove memory cards', 12: 'during the game.',
                 13: CARD, 14: USED, 15: 'If you start the game now, some records', 16: 'cannot be saved.', 17: ALL[0], 18: ALL[1], 19: ALL[2], 20: CARD, 21: USED, 22: 'If you start the game now, your records', 23: 'cannot be saved.',
                 24: ALL[0], 25: ALL[1], 26: ALL[2]},
             1: {3: 'No memory card was found.', 4: 'To save, put the memory card back in', 5: ['Port', 'in Socket', '.'], 6: 'No save file was found.', 7: BACK, 8: '', 9: ['Port', 'in Socket', '.'], 10: 'This is a different save file.', 11: BACK, 12: '', 13: ['Port', 'in Socket', '.'],
                 14: 'Cancel saving?', 15: 'The file could not be saved.', 16: 'Cancel saving?', 17: 'The file could not be loaded.', 18: 'Cancel loading?', 25: ['Yes', '/', 'No'], 26: ['Yes', '/', 'No']}},
    'ERR3': {0: {0: 'The disc cannot be read.', 1: 'Please check it for scratches', 2: 'or dirt.', 3: 'The controller is unplugged, or', 4: 'the memory card is being', 5: 'checked.',
                 6: 'This is not Disc 1.', 7: OPEN, 8: CHANGE, 9: 'After inserting Disc 1,', 10: SHUT, 11: 'This is not Disc 2.', 12: OPEN, 13: CHANGE, 14: 'After inserting Disc 2,', 15: SHUT,
                 16: 'This is not Disc 1 of', 17: '“%s.”' % NAME, 18: OPEN, 19: CHANGE, 20: 'After inserting Disc 1,', 21: SHUT, 22: 'This is not Disc 2 of', 23: '“%s.”' % NAME, 24: OPEN, 25: CHANGE, 26: 'After inserting Disc 2,', 27: SHUT,
                 28: 'Saving...', 29: 'Do not turn off the power.', 30: 'The file could not be saved.'}},
    'ERR4': {0: {0: 'No memory card was found.', 1: 'To save, a memory card', 2: ['must be put back in Port', 'in Socket', '.'], 3: '', 4: 'No save file was found.', 5: 'To save, the memory card you used', 6: ['must be put back in Port', 'in Socket', '.'], 7: '',
                 8: 'Cancel saving?', 9: ['Yes', '/', 'No'], 10: 'The file could not be saved.', 11: 'Cancel saving?', 12: ['Yes', '/', 'No'], 13: 'The disc must be changed.', 14: 'Change discs now?', 15: ['Yes', '/', 'No']}}}
CENTRED = {'ERR4': [(8,), (10, 11), (13, 14)], 'ERR3': [(0, 1, 2), (3, 4, 5), (28, 29), (30,)]}         # paragraphs whose Japanese stood in the middle


def parts(stem, g, n, t, b, wid):
    """[(x, text)] of a line in parts: around the port letter and socket number that the program draws"""
    if len(t) == 3 and t[0] == 'Yes': m = (b[0] + b[2]) / 2; return [(m - 48 - wid(t[0]) / 2, t[0]), (m - wid('/') / 2, '/'), (m + 48 - wid(t[2]) / 2, t[2])]
    port, sock = {('ERR2', 0): (60, 204), ('ERR2', 1): (-180, -36), ('ERR4', 0): (36, 180)}[stem, g]
    return [(port - 5 - wid(t[0]), t[0]), (port + 21, ','), (sock - 5 - wid(t[1]), t[1])] + [(sock + 22, x) for x in t[2:]]


def message(read, stem):
    P = og_adc.Pair(read(stem + '_A.BIN'), read(stem + '_B.BIN')); size = 22 if stem in ('ERR2', 'ERR3') else 23; f = ImageFont.truetype(R, size); up = 4 - f.getbbox('Áj', anchor='ls')[1]
    def wid(t): return f.getbbox(t, anchor='ls')[2] if ' ' not in t else og_adc.line(t, f).getbbox()[2]
    mid = {n: -max(wid(MSG[stem][0][k]) for k in p) // 2 for p in CENTRED.get(stem, []) for n in p}
    if stem == 'ERR4': mid |= dict.fromkeys((0, 1, 4, 5), 31 - wid(MSG[stem][0][2][0]))          # flush with the line of the port
    for g, L in MSG[stem].items():
        for n, t in L.items():
            b = P.box(g, n); old = np.asarray(P.frame(g, n)).astype(int); ink = (255, 255, 255, 255) if stem == 'ERR3' else (0, 0, 0, 255); lines = t.split('\n') if isinstance(t, str) else [t]; nq = len(P.G[g].frames[n])
            for i, l in enumerate(lines):
                im = Image.new('RGBA', (680, 64))
                for x, w in [(mid.get(n, b[0] + 1), l)] if isinstance(l, str) else parts(stem, g, n, l, b, wid):
                    if not w: continue
                    red = w == {25: 'No', 26: 'Yes'}.get(n) and (stem, g) == ('ERR2', 1); im.alpha_composite(og_adc.line(w, f, tuple(old[(old[..., 0] > 150) & (old[..., 3] > 250)][0].tolist()) if red else ink), (round(x) + 339, 0))
                keep = () if len(lines) == 1 else range(3, nq) if i == 0 else range(3)          # two lines: the first has three pieces
                P.text(g, n, im, -340, b[1] + 28 * i + (22 if b[3] - b[1] != 24 else 21) - up, keep, 254 if nq < 3 else 0)
    return dict(zip((stem + '_A.BIN', stem + '_B.BIN'), P.done()))


# --- title screen ---------------------------------------------------------------------------------------------------------------
PLACE = {1: (517, 66), 2: (568, 239), 3: (423, 127), 4: (422, 225), 5: (383, 274), 6: (388, 331), 7: (305, 119), 8: (220, 211), 9: (272, 307)}       # where the program puts the origin of a flying piece
WORDS = {3: ('The', 52, 204, 106), 4: ('Struggles', 78, 312, 161), 5: ('of', 62, 238, 258), 6: ('Ichiro', 60, 421, 258), 7: ('Ogami', 78, 336, 332)}        # frame: word, size, middle, baseline
FIGURE, LOW = (298, 202, 347, 280), 372        # Ogami walks here in front of the logo; PRESS START BUTTON is below
CREAM = (250, 232, 220)


@functools.cache
def brush(t, size, cx, base, turn=6):
    """mask (Z times enlarged) of a thick brushed word that climbs a little"""
    m, y = shape(t, K, size); L = put(m, cx - m.width / Z / 2, base - y / Z); return grow(L, size / 60).rotate(turn, Image.BICUBIC, center=(cx * Z, (base - size * .25) * Z))


def stone(m):
    """dark bevelled filling of the letters, lit from above left"""
    h = np.asarray(down(m).filter(ImageFilter.GaussianBlur(2.6))).astype(float); g = np.gradient(h); v = np.clip(-(-g[0] - g[1]) * -1, -40, 40); c = np.clip(46 + np.where(v < 0, v * .9, v * 2.0), 14, 128)
    return Image.fromarray(np.dstack([c, c, c * 1.02 + 2, np.full(c.shape, 255)]).clip(0, 255).astype('uint8'))


@functools.cache
def series():
    """the small Sakura Wars logo, letters and outline on a clear picture"""
    L = Image.new('RGBA', FULL); P = [(fitted('Wars', (528, 43, 604, 91)), marble((104, 60, 200), ((66, 62, 184), -70, 13, 1.6), ((182, 122, 234), 31, 11, 2.2))), (fitted('Sakura', (429, 40, 522, 97)), marble((236, 20, 84), ((255, 118, 208), 19, 14, 5)))]
    out = functools.reduce(ImageChops.lighter, [grow(m, 1.9) for m, _ in P]); L.alpha_composite(flat(down(out), (70, 34, 60)))
    for m, tex in P: tex = tex.copy(); L.alpha_composite(flat(down(grow(m, .9)), (40, 20, 40))); tex.putalpha(down(grow(m, .5))); L.alpha_composite(tex)
    word(L, (592, 91, 608, 101), 'TM', BLACK, WHITE, 1, font=B, size=8); return L


@functools.cache
def show():
    L = Image.new('RGBA', FULL); word(L, (524, 176, 636, 304), 'From the\nSakura Wars\nRevue Show\n“The Scarlet\nLizard”', BLACK, CREAM, 1.4, font=S, size=18, lead=1.28); return L


def hard(L, halo=None):
    """picture with one bit of transparency; halo = colour of an outline around everything"""
    if halo: o = flat(L.getchannel('A').point(lambda v: 255 if v > 90 else 0).filter(ImageFilter.MaxFilter(3)), halo); o.alpha_composite(L); L = o
    a = np.array(L); a[..., 3] = np.where(a[..., 3] > 110, 255, 0); a[a[..., 3] == 0] = 0; return Image.fromarray(a)


@functools.cache
def piece(n):
    if n in (1, 2): return hard(series() if n == 1 else show(), CREAM if n == 1 else None)
    m = brush(*WORDS[n]); L = flat(down(grow(m, 1.5)), CREAM); L = hard(L); t = stone(m); t.putalpha(down(m)); L.alpha_composite(t); return L


def ground(full, bg, pieces):
    """title picture without lettering: the red ring goes on under the letters (same radius, next free angles), the relief of the big blossom comes from the small one in the corner"""
    hide = np.zeros((480, 640), bool)
    for n, im in pieces.items():
        x, y = PLACE[n][0] - im.width // 2, PLACE[n][1] - im.height // 2; m = Image.new('L', FULL); m.paste(im.getchannel('A'), (x, y)); hide |= wide(np.asarray(m) > 0, 21 if n > 2 else 9)
        if n > 2: hide |= np.roll(wide(np.asarray(m) > 0, 17), (5, 5), (0, 1))
    y, x = np.mgrid[0:480, 0:640].astype(float); dx, dy = x - 324.5, y - 228.5; r = np.hypot(dx / 196, dy / 177); th = np.arctan2(dy / 177, dx / 196); D = full.astype(float) - bg; out = D.copy(); inside = hide & (r < 1.12); out[hide] = 0
    ring = (r > .8) & inside; ys, xs = np.nonzero(ring); acc = np.zeros((len(ys), 3)); got = []
    for sign in 1, -1:
        val, dist = np.zeros((len(ys), 3)), np.full(len(ys), np.inf)
        for k in range(1, 361):
            t = th[ys, xs] + sign * np.radians(k / 2); X = np.rint(324.5 + 196 * r[ys, xs] * np.cos(t)).astype(int); Y = np.rint(228.5 + 177 * r[ys, xs] * np.sin(t)).astype(int); ok = (dist == np.inf) & ~hide[Y.clip(0, 479), X.clip(0, 639)]
            val[ok], dist[ok] = D[Y[ok], X[ok]], k
        got.append((val, dist))
    (a, p), (b, q) = got; w = (q / (p + q))[:, None]; out[ys, xs] = a * w + b * (1 - w)
    b = Image.fromarray(bg.mean(-1).clip(0, 255).astype('uint8')).crop((58, 30, 168, 126)); e = np.asarray(b).astype(float) - np.asarray(b.filter(ImageFilter.GaussianBlur(26))); e = np.asarray(Image.fromarray(np.where(np.abs(e) > 5, e, 0)).resize((264, 230), Image.BICUBIC))
    big = np.zeros((480, 640)); big[114:344, 192:456] = e; out[r <= .8] = 0; out += (big * (r <= .8))[..., None]
    return Image.fromarray((bg + out).clip(0, 255).astype('uint8')).convert('RGBA')


def logo(im, M=None):
    """the English logo with red glow and shadow onto a 640x480 picture"""
    m = functools.reduce(ImageChops.lighter, [brush(*w) for w in WORDS.values()])
    im.alpha_composite(flat(soft(ImageChops.offset(down(grow(m, 3)), 6, 6), 3, .55), (60, 30, 30))); im.alpha_composite(flat(soft(down(grow(m, 6)), 2.2, 1.0), (255, 214, 210))); im.alpha_composite(flat(soft(down(grow(m, 3.2)), .8, 1.2), (238, 44, 44)))
    for w in WORDS: im.alpha_composite(piece(w))
    a = np.asarray(down(grow(m, 3.2))) > 20; assert not a[FIGURE[1]:FIGURE[3], FIGURE[0]:FIGURE[2]].any() and not a[LOW:].any(), 'logo: figure or button covered'


def title(read, e, back):
    A, B_ = bytearray(read('TTLSYS_A.' + e)), read('TTLSYS_B.' + e); P = og_adc.Pair(A, B_); T = P.S[0]; full = Image.fromarray(T[:480, :640]).convert('RGB')
    bg = np.asarray(plain(read, back).convert('RGB').resize(FULL, Image.BICUBIC)).astype(float); im = ground(np.asarray(full), bg, {n: P.frame(0, n) for n in PLACE})
    im.alpha_composite(flat(soft(series().getchannel('A').filter(ImageFilter.MaxFilter(3)), 1.2, 1.2), (255, 246, 240))); im.alpha_composite(series()); im.alpha_composite(show()); logo(im); T[:480, :640] = np.asarray(im)
    F = np.zeros((512, 1024), bool); F[:, 644:] = True; F[340:370, 644:936] = False; T[F] = 0; a = P.G[0]                      # free: everything but the picture and PRESS START BUTTON
    L = {n: piece(n) if n in WORDS or n < 3 else Image.new('RGBA', FULL) for n in PLACE}
    for n in sorted(L, key=lambda n: -(b[2] - b[0] if (b := L[n].getbbox()) else 0)):
        b, q = L[n].getbbox(), a.frames[n][0]; Q = a.quads[q]
        if b is None: Q[:2] = [0, 0]
        else:
            t = np.asarray(L[n].crop(b)); h, w = t.shape[:2]; ww, hh = -(-w // 4) * 4, -(-h // 2) * 2; y, x = next((y, x) for y in range(0, 513 - hh, 2) for x in range(644, 1025 - ww, 4) if F[y:y + hh, x:x + ww].all())
            F[y:min(512, y + hh + 2), x:x + ww + 4] = False; T[y:y + h, x:x + w] = t; Q[:8] = [ww, hh, PLACE[n][0] - b[0], PLACE[n][1] - b[1], x // 4, y // 2, (x + ww) // 4, (y + hh) // 2]
        struct.pack_into('<8h2H', A, a.at + a.q + 20 * q, *Q)
    B_ = bytearray(B_); og_adc.encode(B_, P.T[0][0], T); return {'TTLSYS_A.' + e: bytes(A), 'TTLSYS_B.' + e: bytes(B_)}


# --- title cards ------------------------------------------------------------------------------------------------------------------
PETALS = [[(428, 190), (455, 200), (478, 220), (493, 250), (494, 270), (465, 264), (435, 246), (412, 226), (404, 214), (432, 213)], [(500, 276), (520, 254), (548, 238), (575, 234), (615, 236), (600, 262), (618, 280), (580, 294), (540, 292)],       # of the night picture, 640 x 480
          [(498, 268), (485, 240), (482, 212), (494, 186), (512, 158), (520, 178), (545, 164), (551, 195), (537, 226), (514, 252)], [(494, 280), (468, 278), (435, 290), (408, 308), (400, 330), (440, 330), (480, 308)], [(499, 284), (489, 306), (490, 330), (545, 330), (530, 304)]]


def card(read, f):
    old = plain(read, f); night = f == 'KB00260.PVR'; im = old.resize(FULL, Image.BICUBIC); a = np.asarray(old.convert('RGB')).astype(int); box = np.zeros((256, 512), bool)
    if night: box[82:109, 40:412] = box[112:161, 42:462] = True; m = (a.min(-1) > 205) & (np.ptp(a, -1) < 40)
    else: box[82:104, 38:475] = box[115:156, 28:482] = True; m = (a.min(-1) < 118) | (a[..., 0] - a[..., 2] > 45) & (a[..., 0] - a[..., 1] < 25)
    m = np.asarray(Image.fromarray((wide(m & box, 5) * 255).astype('uint8')).filter(ImageFilter.MinFilter(3))) > 0; m = wide(m, 11) & wide(box, 9); o = old.copy(); fill(o, (0, 0, 512, 256), lambda _: m, 0)
    if night:                      # petals and ground are filled apart, so that the petals keep their edges
        pink = (a[..., 0] > 150) & (a[..., 0] - a[..., 1] > 14) & ~m & (np.mgrid[0:256, 0:512][1] > 300); L = Image.new('L', (512 * Z, 256 * Z))
        for p in PETALS: ImageDraw.Draw(L).polygon([(x * .8 * Z, y / 1.875 * Z) for x, y in p], 255)
        k = np.asarray(down(L))[..., None] / 255 * m[..., None]; ground_, petal = old.copy(), old.copy(); fill(ground_, (0, 0, 512, 256), lambda _: m | wide(pink, 7), 0); fill(petal, (0, 0, 512, 256), lambda _: ~pink, 0)
        c = np.asarray(ground_) * (1 - k) + np.asarray(petal) * k; o = np.asarray(o).copy(); o[m] = c[m]; o = Image.fromarray(o)
    im = o.resize(FULL, Image.BICUBIC); b = Image.new('L', FULL)
    for t, size, y, w in (SHOW, 36, 204, 520), (NAME, 76, 294, 570):
        k, base = shape(t, S, size); k = k.resize((min(k.width, w * Z), k.height), Image.LANCZOS); L = put(k, 320 - k.width / Z / 2, y - base / Z)
        if night:
            im.alpha_composite(flat(soft(ImageChops.offset(down(grow(L, 3.4)), 1, 1), 1.6, .95), (206, 160, 206))); im.alpha_composite(flat(down(grow(L, 2)), (22, 10, 34))); im.alpha_composite(flat(down(grow(L, .3)), WHITE))
        else:
            im.alpha_composite(flat(soft(ImageChops.offset(down(grow(L, 1.6)), 2, 2), 1.4, .8), (50, 46, 60))); im.alpha_composite(flat(down(grow(L, 1.3)), (48, 44, 40))); im.alpha_composite(flat(down(grow(L, .4)), (246, 238, 206)))
            ys = np.arange(480); g = np.array([[250, 246, 222], [150, 134, 84], [222, 206, 150]], float); p = np.interp(ys, [y - size * .7, y - size * .3, y], [0, 1, 2]); c = np.stack([np.interp(p, [0, 1, 2], g[:, i]) for i in range(3)], -1)
            t_ = Image.fromarray(np.repeat(c[:, None], 640, 1).astype('uint8')).convert('RGBA'); t_.putalpha(down(L)); im.alpha_composite(t_)
    return packed(read, f, im)


def saving(read):
    old = np.array(plain(read, 'KB10000.PVR')); a = old.copy()
    for x0, x1, dx in (150, 198, -128), (322, 366, 128): a[28:222, x0:x1] = old[28:222, x0 + dx:x1 + dx]          # the pattern comes back every 128 dots
    glow = slice(28, 222), slice(186, 198); a[glow] = np.maximum(a[glow], old[glow] * (old[glow][..., :3].max(-1, keepdims=True) < 90))
    a[32:226, 220:292, :3] = 0; im = Image.fromarray(a).resize(FULL, Image.BICUBIC); L = Image.new('L', (640 * Z, 480 * Z))
    for t, y in zip('NOWSAVING', (96, 134, 172, 222, 259, 296, 333, 370, 407)): m, _ = shape(t, S, 50); m = m.resize((min(int(m.width * 1.5), 74 * Z) if t != 'I' else m.width * 5 // 4, 33 * Z), Image.LANCZOS); L.paste(255, (round(320 * Z - m.width / 2), y * Z - m.height), m)
    im.alpha_composite(flat(down(grow(L, .6)), WHITE))
    for r, t in ((20, 160, 236, 300), 'Do not\nturn off\nthe power.'), ((404, 160, 620, 300), 'Saving in\nprogress.'): word(im, r, t, WHITE, BLACK, 2.5, font=B, size=30, lead=1.3)
    return packed(read, 'KB10000.PVR', im)


def label(read):
    """disc picture: words along the ring, Ogami between them. The drawn figures of the title screen take the place of the printed ones, which the letters had cut into"""
    old = plain(read, '0GDTEX.PVR'); a = np.array(old).astype(int); y, x = np.mgrid[0:256, 0:256]; r = np.hypot(x - 127.5, y - 127.5); red = (a[..., 0] > 240) & (a[..., 1] < 20); body = (r > 36.5) & (r < 124)
    edge = (r > 124) & (r < 126.5); a[edge, :3] = np.median(a[edge & (a[..., :3].min(-1) > 90) & (np.ptp(a[..., :3], -1) < 40)][:, :3], 0); P = og_adc.Pair(read('TTLSYS_A.BIN'), read('TTLSYS_B.BIN')); near = (a[..., 1] > 165) & (a[..., 0] - a[..., 1] < 24) & (a[..., 0] - a[..., 2] > 40)
    c = np.median(a[near & (r < 45)][:, :3], 0)
    for i in np.arange(36.5, 124, .5): k = body & (r >= i) & (r < i + .5); c = np.median(a[k & near][:, :3], 0) if (k & near).sum() > 5 else c; a[k, :3] = c
    n = 1024; big = Image.new('L', (n, n))
    for t, size, mid, side, rad in ('The Struggles of', 31, -90, 1, 88), ('Ichiro Ogami', 35, 90, -1, 111):
        f = ImageFont.truetype(K, size * 4); W = f.getlength(t); pos = 0
        for i, ch in enumerate(t):
            w = f.getlength(ch); s = f.getlength(t[:i + 1]) - w / 2 - W / 2; ang = np.radians(mid) + side * s / (rad * 4); g = Image.new('L', (480, 480)); ImageDraw.Draw(g).text((240, 240), ch, 255, font=f, anchor='ms', stroke_width=2)
            g = g.rotate(-np.degrees(ang) - 90 * side, Image.BICUBIC); X, Y = 510 + rad * 4 * np.cos(ang), 510 + rad * 4 * np.sin(ang); c = Image.new('L', (n, n)); c.paste(g, (round(X - 240), round(Y - 240))); big = ImageChops.lighter(big, c)
    im = Image.fromarray(a.clip(0, 255).astype('uint8')); d = lambda m: m.resize((256, 256), Image.LANCZOS)
    for g, x_, y_ in (6, -2, 94), (0, 38, 96), (13, 170, 96), (7, 208, 94):
        p = P.frame(1, g); im.alpha_composite(p, (max(0, x_), y_), (max(0, -x_), 0))
    for k, c, q in (3.4, (244, 40, 40), .9), (1.8, (255, 236, 220), 1): im.alpha_composite(flat(soft(d(grow(big, k)), .5, 1.1).point(lambda v: int(v * q)), c))
    t = stone(big.resize((n, n)))                                                   # stone() makes the picture Z times smaller itself
    t.putalpha(d(big)); im.alpha_composite(t); im.putalpha(255); b = np.asarray(im).copy(); keep = ~body & ~edge; b[keep] = np.asarray(old)[keep]
    return packed(read, '0GDTEX.PVR', Image.fromarray(b))


def koubu(read):
    """background of a minigame's menu, out of focus"""
    im = plain(read, 'KB00300H.PVR')
    for y, t in (87, 'Chain'), (137, 'Score'), (187, 'Koubu'):
        a = np.array(im); a[y + 1:y + 18, 23:58] = np.median(a[y + 1:y + 18, 18:22], 1, keepdims=True); im = Image.fromarray(a); L = Image.new('RGBA', im.size, (60, 60, 60, 0)); word(L, (12, y - 2, 70, y + 22), t, (50, 50, 50), font=S, size=14); im.alpha_composite(L.filter(ImageFilter.GaussianBlur(.9)))
    return packed(read, 'KB00300H.PVR', im)


# --- diary (title menu) -------------------------------------------------------------------------------------------------------------
DIARY = {3: ("Today's Plans", 'New Game', 'Continue', 'Extras', 'Options'), 4: ('Extras', 'Play Movies', 'Edit Movies'), 5: {3: 'Stills', 4: 'Minigames', 5: "Today's Plans"},
         6: ('Stills', 'Scarlet Lizard Goods', 'Bromides', 'Album'), 7: {4: 'Autograph Boards', 5: 'Scripts', 6: 'Extras'}, 8: ('Minigames', 'The Blazing Flyer Handout', 'Thank You Again Tonight,\nTicket Taker', 'Showdown in the Bath'),
         9: {4: 'Koubu Inspection: All Clear', 5: 'Card Wars: Speed', 6: 'Clear and Overhead Danger', 7: 'Extras'}, 10: {0: 'Options', 1: 'Cursor Speed', 2: 'Sound', 5: 'Slow', 9: 'Fast', 10: 'Stereo', 11: 'Mono'}, 11: {3: 'Voice', 4: "Today's Plans", 12: 'On', 13: 'Off'}}


def fit(t, font, size, w): return next(f for z in range(size, 5, -1) if (f := ImageFont.truetype(font, z)).getlength(max(t.split('\n'), key=len)) <= w)


def diary(read):
    """every label has its own eight colours (8 k: ink .. 8 k + 7: paper), which the program changes to light it up"""
    d = bytearray(read('TTLDIAA1.BIN')); tw = og_adc.P.tw(512, 512); T = [t for t, _ in og_adc.sheets(d)]; rnd = np.random.RandomState(0)
    for n, L in DIARY.items():
        raw = np.frombuffer(bytes(d), np.uint8, 512 * 512, T[n] + 16); q = raw[tw].copy()
        for k, t in L.items() if isinstance(L, dict) else enumerate(L):
            on = q // 8 == k; ys, xs = np.nonzero(on); x0, y0, x1 = xs.min(), ys.min(), xs.max() + 1; lab = k and not (n == 10 and k > 2 or k > 11); y1 = min(y0 + 40, ys.max() + 1) if lab else ys.max() + 1
            if t in ('Slow', 'Fast'): x0, x1 = (x0 - 9, x1 + 1) if t == 'Slow' else (x0, x1 + 20)
            s = q[y0:y1, x0:x1]; ink = s % 8 < 6; ink[s // 8 != k] = False; rule = ink[-4:].mean(1) > .9 if lab else np.zeros(4, bool); h = y1 - y0 - (len(rule) - rule.argmax() if rule.any() else 0); arrow = None
            if lab and n in (5, 7, 9, 11) and t in ('Extras', "Today's Plans"):
                c = ink[:h].any(0); e = np.flatnonzero(c)[-1]; b = e
                while c[b - 1]: b -= 1
                arrow = b, e + 1, s[:h, b:e + 1].copy()
            z = s[:h]; keep = z[(z // 8 == k) & (z % 8 > 5)]; z[:] = rnd.choice(keep, z.shape)
            f = ImageFont.truetype(S, 38) if not k else fit(t, R, 26, x1 - x0 - 9) if lab else ImageFont.truetype(R, 17 if t in ('Slow', 'Fast') else 25); f = f if k or f.getlength(t) < 222 else fit(t, S, 38, 222)
            if lab and f.size < 21: f = fit(t, C, 24, x1 - x0 - 8)
            f = ImageFont.truetype(C, 19) if '\n' in t else f; wd = max(f.getlength(l) for l in t.split('\n')); base = (y1 - y0 - 12 if lab else 21) if k else h - 9; m = Image.new('L', (max(x1 - x0, 224), y1 - y0)); x = 5 if lab else 0 if t == 'Slow' else 12 if t in ('Stereo', 'On') else 4
            for i, l in enumerate(t.split('\n')): ImageDraw.Draw(m).text((x, base + (17 * i - 12 if '\n' in t else 0)), l, 255, font=f, anchor='ls')
            M = np.asarray(m).astype(float) / 255
            if not k and wd + 2 > x1 - x0:         # the title is wider than its field: more of the page takes its colours
                x1 = x0 + int(wd) + 6; s = q[y0:y1, x0:x1]; z = s[:h]; z[z // 8 != 0] = 7
            M = M[:h, :x1 - x0]; z[:] = np.where(M > .06, 8 * k + np.rint((1 - M) * 6).astype(int), z)
            if arrow: z[:, int(wd) + 14:int(wd) + 14 + arrow[1] - arrow[0]] = arrow[2]
        o = np.zeros(512 * 512, np.uint8); o[tw.ravel()] = q.ravel(); d[T[n] + 16:T[n] + 16 + len(o)] = o.tobytes()
    return bytes(d)


# --- options, menu and timer plates of the scenes -----------------------------------------------------------------------------------
def onto(T, quads, im, x0, y0):
    """a frame drawn as one picture (its corner = x0, y0 from the origin) back into the textures; quads that are not stretched, the last one is on top"""
    a = np.asarray(im); done = np.zeros(a.shape[:2], bool)
    for w, h, cx, cy, u, v, u2, v2, t, _ in reversed(quads):
        x, y = -cx - x0, -cy - y0; kx, ky = T[t].shape[1] / 256, T[t].shape[0] / 256; X, Y = int((u & 255) * kx), int((v & 255) * ky); free = ~done[y:y + h, x:x + w]
        assert ((u2 - 1 & 255) + 1) * kx - X == w and ((v2 - 1 & 255) + 1) * ky - Y == h; T[t][Y:Y + h, X:X + w][free] = a[y:y + h, x:x + w][free]; done[y:y + h, x:x + w] = True


OPTIONS = [('Options', S, 38, -256, -132, (-262, -166, -96, -122)), ('Cursor Speed', R, 26, -253, -45, (-257, -70, -33, -39)), ('Sound', R, 26, -253, 43, (-257, 17, -33, 49)), ('Voice', R, 24, 36, -45, (33, -70, 200, -39)), ('Resume Game', R, 23, 38, 134, (33, 110, 191, 139)),
           ('Slow', R, 17, -266, -9, (-271, -30, -226, -2)), ('Fast', R, 17, -129, -9, (-131, -30, -84, -2)), ('Stereo', R, 25, -245, 78, (-257, 57, -154, 85)), ('Mono', R, 25, -129, 78, (-134, 57, -31, 85)), ('On', R, 25, 45, -9, (36, -30, 91, -2)), ('Off', R, 25, 117, -9, (113, -30, 170, -2))]


def adventure(read):
    A, B_ = bytearray(read('ADVSYS_A.BIN')), bytearray(read('ADVSYS_B.BIN')); g = og_adc.adcs(A)[4]; S_ = og_adc.sheets(A); T = [t.copy() for _, t in S_]; F = lambda n: [g.quads[q] for q in g.frames[n]]
    page = og_adc.draw(g, 0, T); lit = Image.new('RGBA', page.size, (0, 0, 0, 255)); D, E = ImageDraw.Draw(page), ImageDraw.Draw(lit); clean = page.copy()
    for t, font, size, x, y, (x0, y0, x1, y1) in OPTIONS:
        page.paste(clean.crop((x0 + 288, 292, x1 + 288, 292 + y1 - y0) if x0 < 0 else (x0 + 288, 205, x1 + 288, 205 + y1 - y0)), (x0 + 288, y0 + 192)); f = ImageFont.truetype(font, size)
        for d, c in (D, BLACK), (E, WHITE): d.text((x + 288, y + 192), t, font=f, fill=c + (255,), anchor='ls')
    tiny = {6: (-271, 204), 10: (-132, 256)}                       # slow and fast get wider pieces in the free corner of the texture
    for n, (x, u) in tiny.items():
        T[0][488:512, u:u + 48] = np.asarray(lit.crop((x + 288, 165, x + 336, 189))); q = g.frames[n][0]; Q = g.quads[q]; Q[:8] = [48, 24, -x, 27, u // 2, 244, u // 2 + 24, 256]; struct.pack_into('<8h2H', A, g.at + g.q + 20 * q, *Q)
    for n in 2, 3, 4, 5, 11, 12, 13, 14:
        x0, y0, x1, y1 = og_adc.box(g, n); old = og_adc.draw(g, n, T); new = Image.new('RGBA', old.size, (0, 0, 0, 255)); q = F(n)
        new.paste(lit.crop((x0 + 288, y0 + 192, x1 + 288, y1 + 192)))
        for r in q[1:]: b = (-r[2] - x0, -r[3] - y0, -r[2] - x0 + r[0], -r[3] - y0 + r[1]); new.paste(old.crop(b), b)          # underline and stroke
        if n == 5: b = (157, 0, 188, 28); new.paste(old.crop(b), b)                                                              # arrow
        onto(T, q, new, x0, y0)
    onto(T, F(0)[:1], page.crop((0, 0, 512, 384)), -288, -192)
    menu = og_adc.draw(g, 1, T); m = np.array(menu); L = []
    m[10:94, 14:114] = m[10:94, 11:12]; menu = Image.fromarray(m)
    for n, t in (15, 'End Game'), (16, 'Options'), (17, 'Back'):
        y = 13 + 29 * (n - 15); w = Image.new('RGBA', (100, 24), (0, 0, 0, 255))
        for d, x, yy, c in (ImageDraw.Draw(w), 2, 19, WHITE), (ImageDraw.Draw(menu), 16, y + 19, (32, 32, 32)): d.text((x, yy), t, font=ImageFont.truetype(R, 21), fill=c + (255,), anchor='ls')
        L.append((n, w))
    onto(T, F(1), menu, -64, -52)
    for n, w in L: onto(T, F(n), w, *og_adc.box(g, n)[:2])
    for (t, was), s in zip(S_, T):
        l = next(m for m in range(t, len(A)) if A[m:m + 4] == b'PVPL'); og_adc.encode(A, t, s, np.frombuffer(bytes(A), '<u2', 256, l + 16))
    P = og_adc.Pair(bytes(A), bytes(B_)); a = P.G[0]; new = {n: P.frame(0, n) for n in (1, 2, 3)}; T = P.S
    for n, x0, y0, ink in (1, -58, -110, None), (2, -58, -109, [(255, 250, 0), (255, 176, 0)]), (3, -59, -114, [(255, 96, 40), (232, 30, 10)]):
        bx, by = P.box(0, n)[:2]; im = new[n]
        for x, t in (x0, 'TIME'), (32 if n == 2 else 31, 'LIMIT'):
            r = (x - bx, y0 - by, x - bx + 28, y0 - by + 28)
            if n == 2: clear(im, r)
            else:
                p = Image.new('RGBA', im.size); c = ((166, 166, 166), (112, 112, 112), (208, 208, 208)) if n == 1 else ((104, 38, 24), (44, 10, 8), (164, 72, 52)); d = ImageDraw.Draw(p); e = 1 if n == 1 else 2
                d.rounded_rectangle((r[0] - e, r[1] - e, r[2] + e - 1, r[3] + (e - 1 if n == 1 else 5)), 3, c[0] + (255,), c[1] + (255,)); d.line((r[0] + 1, r[1] - e + 1, r[2] - 2, r[1] - e + 1), c[2] + (255,)); q = np.array(p); dial = Image.new('L', im.size); ImageDraw.Draw(dial).ellipse((-bx - 30, -97 - by - 30, -bx + 30, -97 - by + 30), 255)
                q[np.asarray(dial) > 0] = 0; im.alpha_composite(Image.fromarray(q))
            m, _ = shape(t, C, 40); m = grow(m.resize((26 * Z, 17 * Z), Image.LANCZOS), .3); p = lambda c, q=0: (lambda L: (L.alpha_composite(flat(down(grow(m_, q)) if q else down(m_), c)), L)[1])(Image.new('RGBA', (28, 28)))
            m_ = Image.new('L', (28 * Z, 28 * Z)); m_.paste(m, (Z, round(5.5 * Z))); at = r[0], r[1] + 2 * (n == 3)
            if n == 1: im.alpha_composite(p((220, 220, 220)), (at[0] + 1, at[1] + 1)); im.alpha_composite(p((88, 88, 88)), at)
            else:
                y = np.clip((np.arange(28) - 6) / 16, 0, 1)[:, None, None]; g = np.repeat(np.array(ink[0]) * (1 - y) + np.array(ink[1]) * y, 28, 1).astype('uint8'); L = Image.fromarray(g).convert('RGBA'); a_ = down(m_); L.putalpha(a_.point(lambda v: 255 if v > 110 else 0) if n == 2 else a_)
                if n == 3: im.alpha_composite(p((40, 6, 4), .9), at)
                im.alpha_composite(L, at)
        onto(T, [a.quads[q] for q in a.frames[n]], im, bx, by)
    og_adc.encode(B_, P.T[0][0], T[0], P.pal(P.T[0][0])); return {'ADVSYS_A.BIN': bytes(A), 'ADVSYS_B.BIN': bytes(B_)}


# --- theater map ---------------------------------------------------------------------------------------------------------------------
PLATES = [('Entrance', 'Lobby', 'Stage', 'Stage Wing'), ('Business Office', 'Music Room', 'Dressing Room', 'Shop'), ('Courtyard', 'Dining Hall', 'Kitchen', '↑ 2nd Floor'), ('Set Room', '1F Seating', "Manager's Office"), ('Guest Entrance', 'Costume Room')]


def plates(read):
    P = og_adc.Pair(read('XXMAP_A.BIN'), read('XXMAP_B.BIN')); im = Image.fromarray(P.S[1]); X = (0, 127, 255, 383, 511), (0, 191, 351, 511); rnd = np.random.RandomState(0)
    for i, L in enumerate(PLATES):
        for j, t in enumerate(L):
            x0, x1 = X[i > 2][j:j + 2]; y = 32 * i; q = np.array(im); s = q[y:y + 28, x0 + 8:x1 - 6]
            for row in s: v = row[:, :3].min(-1).astype(int); ok = ~wide(np.tile(v < np.percentile(v, 70) - 22, (5, 1)), 5)[2]; row[~ok] = row[rnd.choice(np.flatnonzero(ok), (~ok).sum())] if ok.any() else np.median(s, (0, 1))
            im = Image.fromarray(q); f = fit(t.replace('↑ ', ''), R, 21, x1 - x0 - (36 if t[0] == '↑' else 18)); f = f if f.size > 17 else fit(t, C, 21, x1 - x0 - 16); up = t[0] == '↑'; t = t.replace('↑ ', ''); w = f.getlength(t) + 18 * up
            d = ImageDraw.Draw(im); x = (x0 + x1 + 1 - w) / 2; d.text((x + 18 * up, y + 21), t, font=f, fill=(0, 0, 0, 255), anchor='ls')
            if up: x = round(x) + 5; d.line((x, y + 6, x, y + 22), (0, 0, 0, 255), 2); d.line((x - 5, y + 11, x, y + 5, x + 6, y + 11), (0, 0, 0, 255), 2)
    b = bytearray(P.b); og_adc.encode(b, P.T[1][0], np.asarray(im), P.pal(P.T[1][0])); return bytes(b)


def pictures(read):
    o = {}
    for s in MSG: o.update(message(read, s))
    o.update(title(read, 'BIN', 'KB00140H.PVR')); o.update(title(read, 'BN2', 'KB00270H.PVR')); o.update(adventure(read))
    for f in 'KB00260.PVR', 'KB00260H.PVR': o[f] = card(read, f)
    o['KB10000.PVR'], o['0GDTEX.PVR'], o['KB00300H.PVR'], o['TTLDIAA1.BIN'], o['XXMAP_B.BIN'] = saving(read), label(read), koubu(read), diary(read), plates(read); return o


# --- check sheets --------------------------------------------------------------------------------------------------------------------
def pair(name, L, W=1500, back=(120, 140, 120)):
    """L = [(caption, before, after)] -> work/ogs/system-NAME.png"""
    im = Image.new('RGB', (W, 9000), back); D = ImageDraw.Draw(im); x = y = r = 0
    for t, a, b in L:
        w = max(a.width, 30) + b.width + 8
        if x + w > W: x = 0; y += r + 14; r = 0
        D.text((x, y), t, fill=(255, 255, 0)); im.paste(a, (x, y + 12), a.convert('RGBA')); im.paste(b, (x + max(a.width, 30) + 4, y + 12), b.convert('RGBA')); x += w + 8; r = max(r, a.height, b.height)
    im.crop((0, 0, W, y + r + 14)).save('work/ogs/system-%s.png' % name)


if __name__ == '__main__':
    import ex; from gdi import Gdi
    read = Gdi(ex.disc('og1')).read; os.makedirs('work/ogs', exist_ok=True); N = pictures(read)
    for f, d in N.items(): assert len(d) == len(read(f)), f
    def frames(a, b): o, n = og_adc.Pair(read(a), read(b)), og_adc.Pair(N.get(a, read(a)), N.get(b, read(b))); return o, n
    def same(o, n, g, k): return o.box(g, k) == n.box(g, k) and np.array_equal(np.asarray(o.frame(g, k)), np.asarray(n.frame(g, k)))
    for s, G in MSG.items():
        o, n = frames(s + '_A.BIN', s + '_B.BIN'); pair(s, [('%d.%d' % (g, k), o.frame(g, k), n.frame(g, k)) for g, L in G.items() for k in L])
        for g, a in enumerate(o.G):
            for k in range(a.nf): assert k in G.get(g, {}) or same(o, n, g, k), (s, g, k)
    for e in 'BIN', 'BN2':
        o, n = frames('TTLSYS_A.' + e, 'TTLSYS_B.' + e); pair('title' + e, [('%d' % k, o.frame(0, k), n.frame(0, k)) for k in range(11) if n.box(0, k)]); assert same(o, n, 0, 10) and all(same(o, n, 1, k) for k in range(14))
    o, n = frames('ADVSYS_A.BIN', 'ADVSYS_B.BIN'); pair('timer', [('%d' % k, o.frame(0, k), n.frame(0, k)) for k in (1, 2, 3)])
    for g in 0, 1, 2, 3:
        for k in range(o.G[g].nf): assert (g, k) in ((0, 1), (0, 2), (0, 3)) or same(o, n, g, k), (g, k)
    A = [(og_adc.adcs(d)[4], [t for _, t in og_adc.sheets(d)]) for d in (read('ADVSYS_A.BIN'), N['ADVSYS_A.BIN'])]; pair('options', [('%d' % k, *(og_adc.draw(g, k, T) for g, T in A)) for k in range(18)]); assert all(np.array_equal(*(np.asarray(og_adc.draw(g, k, T)) for g, T in A)) for k in (7, 8, 9))
    pair('cards', [(f, *(Image.fromarray(og_adc.sheets(d)[0][1]).resize((640, 480), Image.BICUBIC) for d in (read(f), N[f]))) for f in ('KB00260.PVR', 'KB00260H.PVR', 'KB10000.PVR')])
    pair('label', [(f, *(Image.fromarray(og_adc.sheets(d)[0][1]).resize((640, 640), Image.BICUBIC) for d in (read(f), N[f]))) for f in ('0GDTEX.PVR', 'KB00300H.PVR')])
    c = og_adc.P.rgba(np.frombuffer(read('TTLDIAA0.BIN'), '<u2', 256, 0x50 + 0x210), 0).reshape(-1, 4); pair('diary', [('%d' % i, *(Image.fromarray(c[np.frombuffer(d, np.uint8, 1 << 18, t + 16)[og_adc.P.tw(512, 512)]].astype('uint8')).crop((0, 0, 290, 384)) for d in (read('TTLDIAA1.BIN'), N['TTLDIAA1.BIN']))) for i, (t, _) in enumerate(og_adc.sheets(read('TTLDIAA1.BIN'))) if i > 2], 1200)
    o, n = frames('XXMAP_A.BIN', 'XXMAP_B.BIN'); pair('map', [('', *(Image.fromarray(p.S[1]) for p in (o, n)))]); assert (o.S[1][160:] == n.S[1][160:]).all() and all((o.S[i] == n.S[i]).all() for i in (0, 2))
    print(len(N), 'files')
