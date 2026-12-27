"""Sakura Wars Online: CG_ALL.DAT, the pictures of the slide show that are screenshots of the Japanese game (numbers as in work/cgall.py). pictures(read) -> {'CG_ALL.DAT': new bytes}; CLI: check sheets work/ons/cg-*.png
Texts come from the game's own English (text/on), letters from its own font (NEC20.FON: 20 dots high, half width 10), plates and lettering from the textures of the other on_art modules at the place where the shot shows them.
Every picture stays in its place: sw3_pic.put raises when one no longer fits."""
import multiprocessing, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageFilter
import on_pics, sw3_pic
import on_art_pvma as A, on_art_pvmh as H, on_art_seta as M
from sw3_gfx import B, C, ROOT
F = 'CG_ALL.DAT'
FONT, TEX = None, {}
DIM, SHADE = .48, .6


# --- tools ------------------------------------------------------------------------------------------------------------------------
def load(read):
    """game font and the textures the shots show: TEX[name] = Japanese, English"""
    global FONT
    d = np.frombuffer(read('NEC20.FON'), 'u1')[:94 * 100]; FONT = np.concatenate([np.zeros((1, 20, 10)), np.stack([d >> 4, d & 15], -1).reshape(94, 20, 10) / 15])          # from blank to ~
    def keep(f, *N, art):
        P = on_pics.Pics(f, read(f)); old = {n: P.S[n].copy() for n in N}; art(P.S)
        for n in N: TEX[f.split('.')[0] + n] = old[n], P.S[n].copy()
    def each(ops):
        def art(S):
            for n, op in ops.items(): im = Image.fromarray(S[n].copy()); op(im); S[n][:] = np.asarray(im)
        return art
    for f, N in (('GAME_POKER', (0, 5)), ('BROADCAST', (1,))): keep(f + '.PVM', *('#%d' % n for n in N), art=each({'#%d' % n: A.ART[f][n] for n in N}))
    for f, N in (('HANDATA_PARI.BP1', ('2#0', '2#6', '2#7', '2#9', '4#5')), ('DFGDATA_PARI.CNK', ('2#5',)), ('HK2_1.CNK', ('0#0', '0#1', '0#2'))): keep(f, *N, art=each({n: M.T[k] for n in N if (k := f.split('.')[0] + ':' + n) in M.T}))
    keep('MAHJONG.PVM', '#4', '#8', '#10', art=H.mahjong); keep('NET_MAP2.BIN', '#0', art=H.ribbon)


def cut(a, r): return a[r[1]:r[3], r[0]:r[2]]


def frame(p, ground, c):
    """dots whose colour does not lie between ground and ink: frames, tails of bubbles"""
    v, u = p[..., :3] - ground, np.array(c) - ground; return np.linalg.norm(v - (v @ u / max(u @ u, 1))[..., None] * u, axis=-1) > 32


def erase(a, r, drop=26, grow=2, dark=1, framed=True):
    """the letters in r (darker than the ground; dark=-1: lighter) go, the ground flows in; -> their colour"""
    p = cut(a, r); L = H.light(p) * dark; flat = L >= np.percentile(L, 50); ink = L < np.median(L[flat]) - drop; mid = ink.copy(); mid[:4] = mid[-4:] = False; mid[:, :4] = mid[:, -4:] = False
    c = p[mid & (L <= np.percentile(L[mid], 12))][:, :3]; c = tuple(int(v) for v in np.median(c, 0)); f = framed & ink & frame(p, np.median(p[flat][:, :3], 0), c); H.heal(p, H.grow(ink & ~f, grow) & ~f, 3, 250); return c


def say(a, x, y, t, ink, size=20, wide=999, align='l'):
    """t in the game's letters: rows of size dots, first one centred on y; align c: x = middle; wide = most dots for a line"""
    for i, l in enumerate(t.split('\n')):
        g = np.concatenate([FONT[ord(k) - 32] for k in l], 1); w = min(round(g.shape[1] * size / 20), wide); m = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, size), Image.BILINEAR)) / 255 if (w, size) != g.shape[::-1] else g
        X = x - w // 2 if align == 'c' else x; Y = y - size // 2 + size * i; p = a[Y:Y + size, X:X + w, :3]; m = m[..., None]; p[:] = (p * (1 - m) + np.array(ink) * m).round()


def write(a, r, t, **k): im = Image.fromarray(a); k.setdefault('font', C); M.put(im, r, t, k.pop('ink'), **k); a[:] = np.asarray(im)


def local(v, r=4):
    """mean over a window"""
    p = np.pad(v, ((r + 1, r), (r + 1, r)), 'edge').cumsum(0).cumsum(1); n = 2 * r + 1; return (p[n:, n:] - p[:-n, n:] - p[n:, :-n] + p[:-n, :-n]) / n / n


def paste(a, name, r, x, y): old, new = (cut(t, r) for t in TEX[name]); p = a[y:y + r[3] - r[1], x:x + r[2] - r[0]]; m = (old != new).any(-1) & (new[..., 3] > 0); p[m, :3] = new[m, :3]          # opaque piece, nothing over it


def swap(a, old, new, x, y):
    """opaque piece at x, y: the difference between the two textures is added; as strong as the old one shows there (light or shade may lie over it)"""
    h, w = old.shape[:2]; p = a[y:y + h, x:x + w, :3]; s, t = p.astype(float).mean(-1), old[..., :3].astype(float).mean(-1); ms, mt = local(s), local(t)
    k = np.clip((local(s * t) - ms * mt + 1) / (local(t * t) - mt * mt + 1), 0, 1)[..., None]; k = np.where(k > .93, 1, k); d = (new[..., :3].astype(float) - old[..., :3]) * (old[..., 3:] > 0); p[:] = np.clip(p + k * d, 0, 255).round()


def off(a, old, x, y, most=.6, grow=1, turns=400):
    """clear piece at x, y: where it is thin the ground is worked out, elsewhere it flows in"""
    h, w = old.shape[:2]; p = a[y:y + h, x:x + w]; o = old[:p.shape[0], :p.shape[1]].astype(float); k = o[..., 3:] / 255; thin = (k[..., 0] < most); q = np.clip((p[..., :3] - k * o[..., :3]) / np.maximum(1 - k, .1), 0, 255).round()
    m = thin & (k[..., 0] > 0); p[m, :3] = q[m]; H.heal(p, H.grow(~thin, grow), 1, turns)


def on(a, new, x, y): im = Image.fromarray(a); im.alpha_composite(Image.fromarray(new), (x, y)); a[:] = np.asarray(im)


def trade(a, name, r, x, y, **k): old, new = (cut(t, r) for t in TEX[name]); off(a, old, x, y, **k); on(a, new, x, y)


# --- what the shots are made of ---------------------------------------------------------------------------------------------------
def lamp(a): swap(a, *(cut(t, (36, 100, 74, 125)) for t in TEX['BROADCAST#1']), 52, 36)


def dialogue(t):
    def op(a): ink = erase(a, (161, 355, 570, 412), grow=3); L = cut(a, (161, 412, 553, 443)); L.size and (L[..., :3].min() < 150) and erase(a, (161, 412, 553, 443), grow=3); say(a, 163, 370, t, ink, 28)
    return op


def menu(x, w, *rows):
    """choices, centred on x: (y, text)"""
    def op(a):
        for y, t in rows: ink = erase(a, (x - w // 2, y - 11, x + w // 2, y + 11)); say(a, x, y, t, ink, wide=w, align='c')
    return op


def bubble(x, y, t, rows=2):
    """six letters of 20 dots in a row; y = middle of the first row"""
    def op(a): ink = erase(a, (x - 1, y - 12, x + 122, y - 8 + 20 * rows)); say(a, x + 1, y, t, ink)
    return op


def name(x, y, t):
    def op(a): ink = erase(a, (x - 2, y - 12, x + 121, y + 12), 34); say(a, x + 2, y, t, ink)
    return op


def plate(x, y, *L):
    """place on the map, game under it, as in the lettering of W_POPUP.CSD; x, y = corner of the cell in that texture"""
    def op(a):
        w = 128 if L[0] in ('Central Park', 'Asakusa', 'Ueno') else 136; p = cut(a, (x + 13, y + 19, x + w - 15, y + 60)); q = p[..., :3].astype(int); H.heal(p, H.grow((q[..., 0] - q[..., 1] > 48) | (H.light(p) < 165), 2), 3, 400); halo = [((255, 240, 205), 1.2)]
        for (dy, h, z), t, c in zip([(22, 38, 21)] if len(L) == 1 else [(22, 20, 19), (42, 18, 16)], L, ((102, 0, 0), (255, 0, 0))): write(a, (x + 11, y + dy, x + w - 13, y + dy + h), t, ink=c, size=z if '\n' not in t else 17, rings=halo, font=B, least=.68)
    return op


def button(r, t): return lambda a: write(a, r, t, ink=erase(a, r, framed=False), size=15, bold=.3)
def card(r, t): return lambda a: write(a, r, t, ink=erase(a, (r[0] - 3, r[1] - 3, r[2] + 6, r[3] + 2), 34), size=17, bold=.2, align='l', least=.7)


# --- the card tables --------------------------------------------------------------------------------------------------------------
LEFT, RIGHT, UP, LOW = 12, 508, 86, 292          # places of the bubbles


def players(*N): return [name(x, y, t) for (x, y), t in zip(((13, 226), (503, 226), (13, 432), (503, 432)), N) if t]


def koikoi(a):
    old, new = (cut(t, (0, 220, 290, 330)) for t in TEX['HANDATA_PARI4#5']); off(a, old, 181, 193, most=.05, grow=2, turns=1500)
    m = np.asarray(Image.fromarray(np.pad((old[..., 3] > 0) * np.uint8(255), 24)).filter(ImageFilter.GaussianBlur(9))) / 255 * .6; p = a[169:327, 157:495, :3]; p[:] = p * (1 - m[..., None]) + np.array((255, 250, 214)) * m[..., None]; on(a, new, 181, 193)          # the light behind the word hides the filled ground
    old, new = TEX['HANDATA_PARI2#0']
    paste(a, 'HANDATA_PARI2#0', (64, 0, 128, 22), 64, 248)
    for r in (20, 70, 88, 95), (0, 100, 30, 122), (92, 100, 122, 122): swap(a, cut(old, r), cut(new, r), 224 + r[0], 16 + r[1])
    trade(a, 'HANDATA_PARI2#9', (32, 24, 64, 48), 312, 88); trade(a, 'HANDATA_PARI2#9', (32, 0, 64, 24), 160, 88)


def revolution(a):
    """the letters throw a shadow 11 dots down"""
    old, new = (cut(t, (0, 0, 256, 86)) for t in TEX['DFGDATA_PARI2#5']); x, y = 198, 195; p = a[y + 11:y + 97, x:x + 256, :3]; q = p / (1 - SHADE * (old[..., 3:] / 255)); p[:] = q.clip(0, 255).round()
    off(a, old, x, y, most=.05, grow=2); on(a, np.dstack([new[..., :3] * 0, (new[..., 3] * SHADE).astype(np.uint8)]), x, y + 11); on(a, new, x, y)


def poker(a):
    trade(a, 'GAME_POKER#0', (128, 0, 256, 32), 338, 154); paste(a, 'GAME_POKER#5', (0, 0, 82, 23), 222, 200); paste(a, 'GAME_POKER#5', (2, 60, 62, 84), 344, 196)


def mahjong(a):
    paste(a, 'MAHJONG#8', (0, 0, 22, 28), 181, 241); b = a[242:264, 310:320].copy(); paste(a, 'MAHJONG#8', (78, 57, 128, 79), 293, 242); a[242:264, 310:320] = b          # the number stays
    trade(a, 'MAHJONG#4', (80, 108, 128, 128), 206, 363)
    for i, x, y in (1, 108, 88), (0, 500, 88): trade(a, 'MAHJONG#10', (32 * i, 64, 32 * i + 32, 96), x, y)


def welcome(a): paste(a, 'NET_MAP2#0', (0, 0, 256, 32), 130, 416); paste(a, 'NET_MAP2#0', (0, 32, 128, 64), 386, 416)


def placed(t, x, y, z):
    """clear texture, z times as large, on the screen (colours times alpha, alpha 0..1)"""
    t = t.astype(np.float32); t[..., 3] /= 255; t[..., :3] *= t[..., 3:]; t = np.pad(t, ((2, 2), (2, 2), (0, 0)))
    r = np.dstack([np.asarray(Image.fromarray(t[..., i]).transform((640, 480), Image.AFFINE, (1 / z, 0, 2 - x / z, 0, 1 / z, 2 - y / z), Image.BILINEAR)) for i in range(4)]); return r[..., :3], r[..., 3:]


def hundred(a):
    """special move over the table of shot 226: table, dimmed; shadow and picture of Sakura; lettering; petals. The first three are built again, the petals stay as they are"""
    old, new = (t[..., :3] * DIM for t in TEX[226]); L = [(p[u[1]:u[3], u[0]:u[2]], x, y, z) for p, u, x, y, z in ((TEX['HK2_10#0'][0], (128, 100, 512, 328), 0, 24, 2), (TEX['HK2_10#1'][0], (0, 0, 512, 512), 0, -32, 1), (TEX['HK2_10#0'][0], (0, 0, 84, 512), 512, -32, 1))]
    J, E = TEX['HK2_10#2']; J = [(J[v:v + 256, u:u + 256], x, y, .902) for u, v, x, y in ((0, 0, 409.4, -2.9), (256, 0, 413.4, 262.5), (0, 256, -9.75, -8.6), (256, 256, -13.4, 262.3))]; E = [(E[:256, u:u + 256], x, y, .902) for u, x, y in ((0, 4.7, -17.5), (256, 401, 262.5))]
    for t in L + J: c, m = placed(*t); old = old * (1 - m) + c
    for t in L + E: c, m = placed(*t); new = new * (1 - m) + c
    p = a[..., :3]; petal = np.asarray(Image.fromarray((p - old).min(-1).clip(0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))).astype(float); w = ((petal - 25) / 30).clip(0, 1)[..., None]
    m = H.grow(np.abs(new - old).max(-1) > 3); p[m] = (new * (1 - w) + p * w)[m].clip(0, 255).round()


def under(a):
    """special move over the table of shot 250: what is English there becomes English here, as strong as the table shows"""
    old, new = (t[..., :3].astype(float) for t in TEX[250]); o, l = old.mean(-1), a[..., :3].mean(-1); mo, ml = local(o, 6), local(l, 6); both, vo, vl = local(o * l, 6) - mo * ml, local(o * o, 6) - mo * mo, local(l * l, 6) - ml * ml
    good = (both > .6 * np.sqrt(np.maximum(vo * vl, 1))) & (vo > 30); f = local(np.where(good, (both / np.maximum(vo, 1)).clip(0, .6), 0), 12) / np.maximum(local(good.astype(float), 12), .2); a[..., :3] = (a[..., :3] + (new - old) * f[..., None]).clip(0, 255).round()


def tags(a):
    """hands of the player: the plates of HANDATA 2#6 and 2#7 at a third of their width"""
    for x, y, i, t in (436, 360, 0, 6), (468, 360, 2, 7), (372, 384, 4, 6), (404, 384, 5, 6), (436, 384, 6, 6), (468, 384, 7, 7), (436, 408, 8, 6), (468, 408, 10, 6), (436, 432, 11, 6):
        erase(a, (x + 1, y + 1, x + 31, y + 15), 20, 1); c = cut(TEX['HANDATA_PARI2#%d' % t][1], (i % 2 * 96, i // 2 * 24, i % 2 * 96 + 96, i // 2 * 24 + 24)); L = H.light(c).astype(float); L[:2] = L[-2:] = 0; m = 1 - L / np.maximum(L.max(0), 1); m[:2] = m[-2:] = 0
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((32, 16), Image.BOX)) / 255; m[:, :2] = m[:, -2:] = 0; p = a[y:y + 16, x:x + 32, :3]; p[:] = p * (1 - m[..., None])


# --- the shots --------------------------------------------------------------------------------------------------------------------
GUIDE = menu(518, 146, (158, 'Ask for a Guide'), (188, 'Look by Myself'), (218, 'Join Tournament'), (248, 'Go Outside'))
ORDER = menu(528, 146, (142, 'Get an Order'), (170, 'Report Order'), (198, 'Go Elsewhere'))
SHOP = menu(528, 146, (150, 'Go Shopping'), (188, 'Go Elsewhere'))
CIE, MELL = "We've got sooo many rooms!\nI'll find you one that's\njust perfect!", "I'll find the room that\nsuits you just right.\nDon't be shy, just ask me!"
LINES = {
    170: "Here we are in Asakusa.\nTee hee, and in Asakusa,\nit's got to be hanafuda!", 171: 'Come, let us begin.', 172: 'I believe in your victory...\nPlease do your best.', 173: "Heh heh! You're coming\nto play with me, right?\nC'mon, let's go!",
    174: "Tee hee! It's still not too\nlate, right? Let's go\nand play together!", 175: "I'm just itchin' to play!\nI'll give it my all with ya!", 176: 'You will play koi-koi?\nBy the way, I just looove\nthe Five Brights!', 177: "Roger.\nI'll back you up...\nGood luck.",
    178: "But if this whole big gate\nwere made of pudding...\nthat'd be a lot to eat!", 179: 'Vanishing, coming back...\nStop doing as you please.\nThere are those who worry!', 180: "All riiight!\nI'll cheer for you as hard\nas I can!",
    181: "If you've come here, then\nyou do know what you're here\nto do, don't you...?", 182: 'Yes.\nI wish you good luck.', 183: "All right, let's do our best\ntogether!", 184: "I see, I see!\nDo your best, and show 'em\nwhat you've got!",
    185: "Tee hee, let's do our best\ntoday, too!\nWell then, shall we go?", 186: 'You will play hanafuda?\nIf you must, then do win,\nnaturally.', 187: 'We have reached Asakusa.\nWell then, shall we play\nsome koi-koi?', 188: "Yeah, let's do this!\nFire it up!",
    189: "What's a nikoniko\nin mahjong?\nIris wants to see it!", 190: "I'm gettin' fired up, too!\nC'mon, let's do our best!", 191: 'Ciao!\nYou came to play?\nI am so happy to see you!', 192: "Roger.\nI'll back you up...\nGood luck.",
    193: "Well then,\nlet's go play right away!\nCome on, come on, let's go!", 194: 'Brace yourself and go to it.\nI will not allow\na disgraceful fight.', 195: "After all, we got to meet!\nLet's play together today!", 196: "Heh, you've got nerve.\nLose, and you'll be sorry!",
    197: 'Very well.\nI will do my best, too,\nto be of help to you...', 198: "All right, I'll come along,\ntoo. Where should we\ngo first?", 199: "That's right, that's right!\nAll right, let's have fun\ntogether!",
    207: "Nice to meet you.\nI'm Sakura Shinguji.", 231: 'Yes, yes, yeees!\nErica has arrived!', 211: CIE, 235: CIE, 214: MELL, 238: MELL, 217: 'Well now, what order shall I\ngive you today?', 219: "Shopping, is it?\nI've got lots of good things\nin stock again today!",
    220: 'Think ya can handle\nthe orders I hand out?', 222: 'Tell me what you would like,\nand I will find a room that\nsuits you.', 225: "We have all kinds of rooms.\nTell me what you want\nand I'll show you the way."}
for new, same in (241, 217), (243, 219), (244, 220), (246, 222), (249, 225): LINES[new] = LINES[same]
SHOTS = {n: [dialogue(t)] for n, t in LINES.items()}
for m, N in (GUIDE, (211, 214, 222, 225, 235, 238, 246, 249)), (ORDER, (217, 220, 241, 244)), (SHOP, (219, 243)):
    for n in N: SHOTS[n].append(m)
SHOTS[203] = [menu(471, 180, (184, 'Go Play'), (208, 'Great Bath'), (232, 'Bromide Swap'), (256, 'My Room Chat'), (280, 'Talk Show'), (304, 'Go to Room'))]
SHOTS[204] = [bubble(20, 135, 'Sure is!'), bubble(163, 116, 'Oh, no...', 1), bubble(358, 116, 'What a view,\nnyo~'), bubble(493, 138, "I'll be\nwaiting!"), name(160, 285, 'Pierre'), name(368, 283, 'Tsubohn'), name(14, 383, 'Sakurataro'), name(502, 387, 'Kotori'),
              button((204, 422, 277, 442), 'Trade Card'), button((285, 422, 356, 442), 'Leave'), button((367, 422, 435, 442), 'Room Setup')]
SHOTS[205] = [name(200, 88, 'Pierre'), name(425, 85, 'Tsubohn'), name(12, 292, 'Kotori'), name(506, 387, 'Sakurataro'), bubble(199, 120, 'Mine now!'), bubble(427, 114, 'Welcooome!'), bubble(12, 322, 'Victory\npose!')]
SHOTS[205].append(lambda a: say(a, 211, 433, 'Come to my room!!', erase(a, (208, 422, 460, 445), dark=-1)))
SHOTS[206] = [card((x, y + d - 10, x + 116, y + d + 10), t) for x, y, *L in ((50, 217, 'Sakura Shinguji', 'Imperial Combat Revue'), (188, 217, 'Sumire Kanzaki', 'Imperial Combat Revue'), (342, 217, 'Hanabi Kitaoji', 'Paris Combat Revue'), (478, 219, 'Erica Fontaine', 'Paris Combat Revue')) for d, t in zip((0, 33), L)]
SHOTS[206] += [menu(319, 224, (276, 'Flower Division Talk Show')), name(61, 307, 'Sakurataro'), name(61, 365, 'Tsubohn'), name(462, 307, 'Kotori'), bubble(195, 312, 'Sakuraaa!'), bubble(331, 312, 'clap clap'), bubble(195, 370, 'Salute!!'), welcome]
CENTRAL, ASAKUSA, UENO, ARC, EIFFEL = ['Central Park'], ['Asakusa', 'Hanafuda'], ['Ueno', 'Mahjong'], ['Arc de Triomphe', 'Daifugo'], ['Eiffel Tower', 'Poker']; CHAT, THEATER = ['Chat Noir'], ['Grand Imperial\nTheater']
for n, x, y, L in ((208, 143, 73, CENTRAL), (230, 143, 73, CENTRAL), (232, 143, 70, CENTRAL), (254, 143, 70, CENTRAL), (210, 108, 73, ARC), (234, 108, 74, ARC), (213, 150, 62, ASAKUSA), (237, 150, 63, ASAKUSA), (216, 72, 189, CHAT), (240, 72, 190, CHAT),
                   (218, 444, 216, THEATER), (242, 364, 208, THEATER), (221, 380, 65, EIFFEL), (245, 380, 66, EIFFEL), (224, 421, 64, UENO), (248, 421, 65, UENO)): SHOTS[n] = [plate(x, y, *L)]
for n, t in (215, 'Yes! I won!'), (239, 'Tee hee,\nwe won!'): SHOTS[n] = [koikoi, tags, *players('Tsubohn', 'Pierre', None, 'Kotori'), bubble(LEFT, UP, 'No waaaay!'), bubble(RIGHT, UP, 'Oh, no...'), bubble(LEFT, LOW, 'Five\nBrights!'), bubble(RIGHT, LOW, 'Hooraaay!'), bubble(LEFT, 428, t)]
for n in 212, 236: SHOTS[n] = [revolution, *players('Kotori', None, 'Sakurataro', 'Pierre'), bubble(LEFT, UP, "I've got a\nbad feeling"), bubble(RIGHT, UP, 'Hyah!'), bubble(LEFT, LOW, 'Waaaaah!'), bubble(RIGHT, 222, "It's a\nrevolution!")]
for n, t in (223, "That's just\ntoo mean!"), (247, "Erica's in\nbig trouble!"): SHOTS[n] = [poker, bubble(LEFT, UP, 'Still going\nup!'), bubble(LEFT, 223, "Don't pick\non me!"), bubble(RIGHT, UP, 'Bwahahahaha!'), bubble(RIGHT, 223, 'Yay, yay!\nSo cool!'), bubble(LEFT, LOW, 'Really?!'), bubble(LEFT, 428, t), bubble(RIGHT, 428, 'Oh my, a\nhuge flop!')]
for n in 226, 250: SHOTS[n] = [mahjong, *players('Pierre', 'Tsubohn', 'Sakurataro', 'Kotori'), bubble(LEFT, LOW, 'I am\njustice!'), bubble(RIGHT, LOW, 'Here I go!')]
for n in 202, 209, 233: SHOTS[n] = []
for n in SHOTS: SHOTS[n].insert(0, lamp)
for n in 227, 228: SHOTS[n] = [hundred]
for n in 251, 252: SHOTS[n] = [under]


def draw(n, a):
    a = a.copy()
    for op in SHOTS[n]: op(a)
    return a


# --- file -------------------------------------------------------------------------------------------------------------------------
def places(d): return [m.start() + 8 for m in re.finditer(rb'AGR[12]\0{4}ADCG', d)]


def picture(d): return sw3_pic.picture(sw3_pic.body(d, 8)[0])


def redo(t):
    n, d = t; old = picture(d); new = old.copy(); new[:480, :640] = draw(n, old[:480, :640]); return n, sw3_pic.put(d, 8, {0: new}), old[:480, :640], new[:480, :640]


def pictures(read, show=None):
    d = read(F); O = places(d); load(read); assert all((o - 8) % 2048 == 0 for o in O); E = [o - 8 for o in O[1:]] + [len(d)]; out = bytearray(d)
    for n in 226, 250: a = picture(d[O[n] - 8:E[n]])[:480, :640]; TEX[n] = a, draw(n, a)          # the cut-ins lie over these two
    with multiprocessing.get_context('fork').Pool(6) as p:
        for n, new, *ims in p.imap_unordered(redo, [(n, d[O[n] - 8:E[n]]) for n in sorted(SHOTS)]):
            a = O[n] - 8; assert len(new) == E[n] - a, n; out[a:E[n]] = new
            if show is not None: show[n] = ims
    out = bytes(out); assert places(out) == O and len(out) == len(d); return {F: out}


if __name__ == '__main__':
    import ex; from gdi import Gdi
    from PIL import ImageDraw
    g = Gdi(ex.disc('ont')); show = {}; old = g.read(F); new = pictures(g.read, show)[F]; O = places(old); E = O[1:] + [len(old) + 8]
    assert len(O) == 284 and all((old[o - 8:e - 8] == new[o - 8:e - 8]) == (n not in SHOTS) for n, (o, e) in enumerate(zip(O, E)))
    N = sorted(show)
    for k in range(0, len(N), 28):
        W = Image.new('RGB', (1950, 10 * 252)); D = ImageDraw.Draw(W)
        for i, n in enumerate(N[k:k + 28]):
            for j in 0, 1: W.paste(Image.fromarray(show[n][j]).convert('RGB').resize((320, 240), Image.BOX), (i % 3 * 652 + 321 * j, i // 3 * 252 + 11))
            D.text((i % 3 * 652, i // 3 * 252), str(n), fill=(255, 255, 0))
        W.save(ROOT + '/work/ons/cg-%d.png' % (k // 28 + 1))
