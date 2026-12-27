"""Online: pictures of the .CSD .CSX .CNK .BP1 files A to M: cut-ins of the special moves (HK2_*, HK3_*), daifugo, hanafuda and the plates all card games share, main menu, save file window, tournament banner.
pictures(read) -> {file name: new bytes}; CLI: check sheets work/ons/seta-*.png (Japanese left, English right)
The letters of a cut-in come in one after the other: the CSBD chunk (Ninja sprites: x, y, w, h as floats, then the texture rectangle) says where. MOVE changes places on the 640x480 screen, so that the first word stands left."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import on_pics, prs
from sw3_gfx import B, C, K, ROOT, S, fill, clear
from sw3_art_mini import inside

BLACK, WHITE, Q = (0, 0, 0), (255, 255, 255), 4


# --- drawing ----------------------------------------------------------------------------------------------------------------------
def ramp(size, colours, y0, y1):
    """colours from y0 to y1, top to bottom"""
    t = np.clip((np.arange(size[1]) - y0) / max(1, y1 - y0 - 1), 0, 1) * (len(colours) - 1); c = np.array(colours, float)
    v = np.stack([np.interp(t, range(len(c)), c[:, i]) for i in range(3)], -1); return Image.fromarray(np.repeat(v[:, None], size[0], 1).round().astype(np.uint8))


def ends(f, l): b = f.getbbox(l, anchor='ls'); return b[0], b[2]


def put(im, box, t, ink, rings=(), shadow=None, glow=None, font=B, size=99, least=.75, align='c', lead=1, slant=0, bold=0, alpha=255, low=0, tall=None):
    """t (lines) in the box, middle of its capitals on the middle of the box + low. ink = colour, list of colours or picture; rings = (colour, width), widest first; shadow = (dx, dy, colour or list); glow = (colour, width, blur, strength).
    The largest size up to size for which the box is high enough and the letters keep that part (least) of their width; bold = letters thicker by that; tall = height of a line's capitals to allow (default: the lines fill the box)"""
    x0, y0, x1, y1 = box; L = t.split('\n'); wide = max([w for _, w in rings], default=0); W, H = im.size
    for z in range(size, 5, -1):
        f = ImageFont.truetype(font, z * Q); cap = -f.getbbox('H', anchor='ls')[1] / Q; w = max(ends(f, l)[1] - ends(f, l)[0] for l in L) / Q + 2 * wide + cap * abs(slant) * .7
        if (tall or y1 - y0) >= cap + 2 * wide + z * lead * (len(L) - 1) and (x1 - x0) >= w * least: break
    q = min(1, (x1 - x0) / w); first = (y0 + y1) / 2 + low + cap / 2 - z * lead * (len(L) - 1) / 2
    def mask(sw):
        m = Image.new('L', (round(W * Q / q), H * Q)); d = ImageDraw.Draw(m)
        for i, l in enumerate(L):
            a, b = ends(f, l); x = (x0 / q + wide) * Q - a if align == 'l' else (x0 + x1) / 2 / q * Q - (a + b) / 2; d.text((x, (first + i * z * lead) * Q), l, 255, font=f, anchor='ls', stroke_width=round(sw * Q))
        if slant: m = m.transform(m.size, Image.AFFINE, (1, slant / q, -slant / q * (first - cap / 2 + z * lead * (len(L) - 1) / 2) * Q, 0, 1, 0), Image.BICUBIC)
        return m.resize((W, H), Image.LANCZOS)
    out = Image.new('RGBA', im.size)
    def lay(c, m, x=0, y=0):
        if x or y: n = Image.new('L', im.size); n.paste(m, (x, y)); m = n
        b = m.getbbox()
        if not b: return
        c = c if isinstance(c, Image.Image) else ramp(im.size, c, b[1], b[3]) if isinstance(c, list) else Image.new('RGB', im.size, c); c = c.convert('RGBA'); c.putalpha(m)
        if not out.getbbox(): out.paste(c)
        else: out.alpha_composite(c)
    all_ = mask(wide)
    if glow:
        g = mask(wide + glow[1])
        if shadow: s = Image.new('L', im.size); s.paste(g, shadow[:2]); g = Image.fromarray(np.maximum(np.array(g), np.array(s)))
        lay(glow[0], g.filter(ImageFilter.GaussianBlur(glow[2])).point(lambda v: min(255, int(v * glow[3]))))
    if shadow: lay(shadow[2], all_, *shadow[:2])
    for c, w in rings: lay(c, mask(w))
    lay(ink, mask(bold)); b = all_.getbbox()
    if b[0] < x0 - 3 or b[1] < y0 - 4 or b[2] > x1 + 3 or b[3] > y1 + 4: print('outside', t.replace('\n', '|'), z, round(q, 2), b, box)
    if alpha < 255: out.putalpha(out.getchannel('A').point(lambda v: v * alpha // 255))
    im.alpha_composite(out); return z


def face(im, rect, bad):
    """the colours inside the old lettering, spread over the whole picture: rect of the letters, bad(rgb) = outlines"""
    a = np.array(im); x0, y0, x1, y1 = rect; hit = np.ones(a.shape[:2], bool); p = a[y0:y1, x0:x1]; hit[y0:y1, x0:x1] = bad(p[..., :3].astype(int)) | (p[..., 3] < 200)
    a[hit] = 1, 0, 1, 255; o = Image.fromarray(a); fill(o, (0, 0, *o.size), lambda v: (v == (1, 0, 1)).all(-1), 1); return o


def dark(v): return lambda a: a.max(-1) < v
def white(a): return a.min(-1) > 205


T, MOVE = {}, {}


def art(*names):
    def f(g):
        for n in names: T[n] = g
        return g
    return f


# --- cut-ins ----------------------------------------------------------------------------------------------------------------------
def fight(colour, shine, *words, font=K, wipe=None):
    """attack of a card player: coloured letters, black outline, glow; half transparent like the others. words = (box, text, size)"""
    def op(im):
        im.paste((0, 0, 0, 0), wipe or (0, 0, *im.size))
        for box, t, z, *c in words: put(im, box, t, colour, [((10, 10, 20), 3.6)], glow=(shine, 2.5, 5, 1.1), font=font, size=z, alpha=OPAQUE)
    return op


def neon(colour, *words, font=K, wipe=None, size=99):
    """special move: white outline, glow in the colour of the letters"""
    def op(im):
        im.paste((0, 0, 0, 0), wipe or (0, 0, *im.size))
        for box, t, *c in words: c = c[0] if c else colour; put(im, box, t, c, [(c, 2.6), (WHITE, 1.7)], glow=(c, 2, 4, 1.3), font=font, size=size, lead=.95)
    return op


OPAQUE = 187
A, a_ = (12, 12, 244, 244), (268, 12, 500, 244)
T['HK2_1:0#2'] = fight((255, 102, 187), (255, 204, 255), (A, 'Hundred', 110), (a_, 'Flowers', 110))
MOVE['HK2_1'] = {(520, 120): (136, 110), (120, 120): (520, 120), (520, 360): (506, 360)}
T['HK2_4:0#2'] = fight((238, 17, 17), (255, 119, 119), ((290, 10, 502, 222), 'Sanchin', 110), ((290, 258, 502, 470), 'Tensho', 110))
MOVE['HK2_4'] = {(524, 116): (124, 116), (116, 116): (524, 116), (524, 364): (514, 364)}
QUARTER = {(524, 116): (124, 116), (524, 364): (516, 116), (116, 116): (124, 364), (116, 364): (516, 364)}          # columns from the right -> lines
T['HK2_D:0#2'] = fight((136, 17, 255), (204, 85, 255), ((290, 10, 502, 222), 'Falling', 80), ((290, 258, 502, 470), 'Blossoms,', 80), ((10, 10, 222, 222), 'Crying', 80), ((10, 258, 222, 470), 'Birds', 80))
MOVE['HK2_D'] = QUARTER


@art('HK2_E:0#2')
def _(im):
    clear(im, (0, 0, *im.size)); L = Image.new('RGBA', (464, 232)); k = dict(rings=[((10, 10, 20), 3.6)], glow=(WHITE, 2.5, 5, 1.1), font=K, alpha=OPAQUE); ink = 255, 255, 255
    put(im, (290, 10, 502, 222), 'Sirius', ink, size=90, **k); put(L, (12, 10, 452, 222), 'Transformed', ink, **k); im.paste(L.crop((0, 0, 232, 232)), (280, 248)); im.paste(L.crop((232, 0, 464, 232)), (0, 0))


MOVE['HK2_E'] = {(524, 116): (124, 116), (524, 364): (280, 384), (116, 116): (512, 384)}
T['HK2_2:0#2'] = fight((238, 119, 255), (255, 187, 255), ((398, 14, 498, 114), 'Dance', 44), ((390, 124, 506, 228), 'of', 44), ((390, 236, 506, 356), 'the', 44), ((390, 364, 506, 468), 'Undying', 44), ((12, 156, 236, 404), 'Bird', 110))
MOVE['HK2_2'] = {(520, y): (100, y) for y in (104, 192, 288, 384)} | {(124, 280): (510, 300)}


@art('HK2_6:0#2')
def _(im):
    fight((0, 187, 0), (102, 255, 102), (A, 'Mahjong', 100), (a_, 'Tile', 100), wipe=(0, 0, 512, 250))(im); pink = 221, 85, 255
    a = np.array(im); a[266:336, 14:46] = a[268, 14]; im.paste(Image.fromarray(a))
    put(im, (15, 270, 45, 334), 'Ro\nbo', pink, [(BLACK, 1.2)], size=21, lead=1.15, low=1)


def pieces(im, n, line, parts):
    """a line of n x h dots drawn by line(picture), cut into parts (from, to, x of the piece's left end, its place in the texture)"""
    L = Image.new('RGBA', (n, parts[0][3][3] - parts[0][3][1])); line(L)
    for x0, x1, x, (u, v, u1, v1) in parts: im.paste((0, 0, 0, 0), (u, v, u1, v1)); im.paste(L.crop((x0, 0, x1, L.height)), (u + x0 - x, v))


@art('HK2_F:0#2')
def _(im):
    clear(im, (0, 0, *im.size)); k = dict(rings=[((10, 10, 20), 4)], glow=((102, 238, 255), 2.5, 5, 1.1), size=62, alpha=OPAQUE); ink = 0, 119, 255
    def line(L):
        for x0, x1, t in ((22, 146, 'Let’s'), (160, 326, 'Sing'), (342, 616, 'Together!')): put(L, (x0, 8, x1, 96), t, ink, **k)
    pieces(im, 640, line, [(16, 152, 16, (16, 8, 168, 112)), (152, 248, 136, (136, 112, 248, 216)), (248, 334, 248, (248, 112, 352, 216)), (334, 432, 328, (200, 216, 304, 320)), (432, 528, 432, (304, 216, 400, 320)), (528, 624, 528, (400, 216, 496, 320))])


@art('HK3_15:0#0')
def _(im):
    b = 0, 119, 255; clear(im, (128, 288, 224, 400)); clear(im, (64, 400, 512, 512))
    def line(L): put(L, (10, 10, 534, 102), 'I’m so happy...', b, [(b, 2.6), (WHITE, 1.7)], glow=(b, 2, 4, 1.3), size=76)
    pieces(im, 544, line, [(0, 96, 0, (128, 288, 224, 400)), (96, 544, 96, (64, 400, 512, 512))])


T['HK3_01:0#4'] = neon((255, 102, 187), ((192, 8, 360, 176), 'Cherry'), ((192, 192, 360, 360), 'Blossoms'), ((8, 8, 176, 176), 'in Full'), ((8, 192, 176, 360), 'Glory'), size=62, wipe=(0, 0, 368, 368))
FOUR = {(516, 124): (124, 124), (516, 356): (516, 124), (124, 124): (124, 356), (124, 356): (516, 356)}; MOVE['HK3_01'] = FOUR


@art('HK3_02:0#4')
def _(im):
    v = 238, 119, 255; neon(v, ((152, 8, 280, 136), 'Violet'), ((8, 296, 136, 424), 'Iris'), size=62, wipe=(0, 0, 288, 432))(im); L = Image.new('RGBA', (288, 144)); neon(v, ((8, 8, 280, 136), 'Immortal'), size=66)(L)
    im.paste(L.crop((0, 0, 144, 144)), (144, 144)); im.paste(L.crop((144, 0, 288, 144)), (0, 0))


MOVE['HK3_02'] = {(520, 112): (100, 96), (520, 368): (100, 240), (120, 96): (244, 240), (120, 240): (520, 112), (120, 384): (520, 384)}
T['HK3_04:0#0'] = neon((238, 17, 17), ((20, 224, 500, 376), 'Seienchin'), wipe=(8, 216, 512, 384), size=130)
MOVE['HK3_04'] = {(140, 268): (156, 268), (508, 268): (492, 268)}


@art('HK3_06:0#0')
def _(im):
    for wipe, box, t in (((0, 0, 200, 100), (12, 14, 164, 92), 'Ultimate'), ((0, 340, 512, 440), (16, 352, 494, 430), 'Blazing Red Dragon Ascent')):
        clear(im, wipe); put(im, box, t, (0, 170, 0), [((0, 130, 0), 3), (WHITE, 1.7)], glow=((0, 60, 0), 2, 3.5, 1.3), font=K, size=62)


T['HK3_13:0#0'] = neon((136, 17, 255), ((192, 72, 360, 240), 'Petals'), ((192, 304, 360, 472), 'Adrift'), size=76, wipe=(0, 64, 368, 480))
MOVE['HK3_13'] = {(516, 124): (124, 124), (124, 124): (516, 124)}


@art('HK3_14:0#0')
def _(im):
    clear(im, (0, 64, 368, 480)); L = Image.new('RGBA', (368, 184)); neon((0, 119, 255), ((10, 10, 358, 174), 'Bladeflash'), size=100)(L); im.paste(L.crop((0, 0, 184, 184)), (184, 64)); im.paste(L.crop((184, 0, 368, 184)), (184, 296))


MOVE['HK3_14'] = {(516, 124): (228, 380), (516, 356): (412, 380), (124, 124): (516, 124), (124, 356): (124, 124)}


@art('HK3_22:0#4')
def _(im):
    clear(im, (312, 24, 400, 456)); clear(im, (408, 24, 496, 240))
    for box, t in (((412, 34, 492, 134), '100'), ((412, 148, 492, 236), 'years'), ((316, 80, 396, 190), 'too'), ((316, 208, 396, 318), 'early'), ((316, 336, 396, 446), '!!')): put(im, box, t, [(255, 255, 90), (255, 190, 30), (240, 90, 20)], [((60, 0, 0), 4), ((140, 0, 0), 2)], font=K, size=66 if t == '!!' else 46)


MOVE['HK3_22'] = {(580, 132): (60, 132), (60, 268): (580, 268)}


@art('HK3_23:0#2')
def _(im):
    clear(im, (0, 0, *im.size))
    for box, t in (((66, 60, 456, 186), 'Fall into'), ((90, 304, 436, 440), 'Hell!')): put(im, box, t, (85, 0, 238), [((104, 60, 250), 3), (WHITE, 1.7)], glow=((68, 0, 136), 7, 5, 1.4), font=K, size=120)


@art('HK3_24:0#0')
def _(im):
    clear(im, (176, 0, 512, 336))
    for y, t in ((0, 'Begone,'), (168, 'Foes!')): put(im, (354, y + 12, 502, y + 156), t, [(90, 10, 40), (190, 0, 190)], [((24, 0, 0), 3.2)], glow=((204, 0, 255), 2, 4, 1.2), font=K, size=66)


MOVE['HK3_24'] = {(516, 124): (124, 124), (124, 124): (516, 124)}


@art('HK3_27:0#0')
def _(im):
    clear(im, (72, 280, 512, 376)); clear(im, (168, 384, 472, 488))
    for box, t in (((84, 292, 500, 366), 'I’ll take good'), ((180, 396, 460, 476), 'care of you!')): put(im, box, t, [(170, 120, 255), (225, 190, 255)], [((32, 0, 136), 2.6)], glow=((119, 255, 255), 2, 4, .9), font=K, size=62)


T['HK3_28:0#0'] = neon((34, 102, 255), ((338, 10, 502, 174), 'Demon', (238, 34, 68)), ((338, 194, 502, 358), 'Stars'), size=76, wipe=(144, 0, 512, 368))
MOVE['HK3_28'] = {(516, 124): (124, 124), (124, 124): (516, 124)}


# --- daifugo ----------------------------------------------------------------------------------------------------------------------
PURPLE = 60, 20, 80


@art('DFGDATA_PARI:2#5')
def _(im):
    old = im.copy(); clear(im, (0, 0, *im.size)); bad = lambda a: (a.max(-1) < 130) | white(a)
    for (y0, y1), t in (((0, 84), 'Revolution!'), ((88, 170), 'Revolution'), ((172, 254), 'Reversal!')):
        put(im, (13, y0 + 4, 243, y1 - 4), t, face(old, (0, y0, 256, y1), bad), [(BLACK, 5), (WHITE, 3.8), (PURPLE, 1.6)], font=S, size=72, least=.68)


@art('DFGDATA_PARI:2#6')
def _(im):
    clear(im, (0, 0, *im.size))
    put(im, (30, 8, 222, 92), 'Downfall', [(20, 80, 180), (60, 170, 210), (110, 225, 220)], [((8, 20, 30), 4.6), (WHITE, 2.8)], shadow=(3, 4, BLACK), size=66, least=.7)
    for y, x0, x1, t, c in ((146, 8, 170, 'Joker', [(255, 150, 20), (240, 130, 0)]), (206, 96, 250, 'Killer', [(255, 235, 40), (250, 200, 0)])):
        L = Image.new('RGBA', im.size); put(L, (48, 92, 208, 164), t, c, [(BLACK, 3.6)], shadow=(-1, 3, WHITE), font=K, size=66); M = Image.new('RGBA', im.size); put(M, (48, 92, 208, 164), t, WHITE, [(BLACK, 5)], shadow=(-1, 3, BLACK), font=K, size=66)
        M.alpha_composite(L); M = M.rotate(15, Image.BICUBIC); im.alpha_composite(shift(M, (x0 + x1) // 2 - 128, y - 128))


def shift(im, x, y): o = Image.new('RGBA', im.size); o.paste(im, (x, y)); return o


@art('DFGDATA_PARI:2#7')
def _(im):
    clear(im, (0, 0, *im.size)); k = dict(font=S, slant=.2)
    for box, t, c, e, l, z in (((8, 4, 206, 84), 'Counter', [(190, 30, 240), (200, 110, 235), (225, 190, 255)], (100, 10, 40), (240, 190, 250), 64), ((8, 86, 206, 152), '8-Stop!', [(150, 130, 255), (120, 110, 240), (235, 215, 255)], (90, 0, 60), (225, 205, 255), 60),
                               ((14, 172, 212, 254), '8-Stop!', [(150, 210, 20), (70, 160, 40), (190, 235, 60)], (10, 70, 40), (225, 255, 150), 66)): put(im, box, t, c, [(e, 3.6), (l, 1.2)], size=z, **k)


@art('DFGDATA_PARI:2#9')
def _(im):
    clear(im, (0, 0, *im.size)); D = 50, 20, 90
    for y, t, c in ((22, 'Tycoon', [(235, 90, 200), (255, 90, 120)]), (69, 'Rich', [(255, 200, 100), (255, 250, 90)]), (117, 'Poor', [(140, 250, 100), (80, 255, 190)]), (165, 'Beggar', [(80, 160, 230), (100, 80, 220)])): put(im, (8, y - 20, 122, y + 20), t, c, [(WHITE, 4), (D, 2.8)], size=37, least=.8, low=-1 if t in ('Tycoon', 'Beggar') else 0)
    put(im, (140, 4, 244, 36), 'I’m Out!', [(255, 150, 235), (255, 225, 200)], [((110, 50, 50), 2.4)], font=S, size=32); put(im, (152, 45, 232, 76), 'Pass!', [(120, 210, 235), (225, 205, 255), (110, 215, 235)], [((55, 15, 120), 2.4)], font=S, size=32)


GOLD, BROWN = [(255, 240, 130), (255, 205, 70), (225, 150, 30)], (90, 50, 10)
PLATE = {'DFGDATA_PARI': (S, [(140, 255, 250), (130, 235, 190), (150, 240, 150)], (75, 55, 15)), 'DFGDATA_TEITO': (B, [(255, 225, 60), (250, 200, 40), (255, 235, 130)], (110, 45, 25))}


def results(im, f):
    font, c, e = PLATE[f]; p = f.endswith('PARI')
    def tag(x, y, t, c):
        for r in ((11, 8, 69, 42),) if p else ((10, 12, 70, 38), (16, 8, 65, 41), (8, 15, 73, 32)): inside(im, (x + r[0], y + r[1], x + r[2], y + r[3]), HIT[p], 2)
        put(im, (x + 10, y + 7, x + 70, y + 41), t, c, [((55, 20, 120) if p else (70, 25, 80), 2)], shadow=(1, 2, (55, 20, 120) if p else (60, 20, 70)), font=font, size=30 if p else 25)
    inside(im, (30, 12, 226, 52) if p else (24, 14, 232, 50), HEAD[p], 2); put(im, (34, 10, 222, 54), 'Final Results', c, [(e, 2)], shadow=(1, 2, e), font=font, size=34, least=.8)
    tag(176, 64, 'Win', [(120, 255, 200), (150, 240, 255)] if p else [(255, 225, 90), (250, 245, 100)]); tag(176, 112, 'Lose', [(255, 180, 60), (255, 240, 90)] if p else [(130, 190, 250), (200, 215, 255)])
    R = [('1st', [(150, 190, 255), (180, 245, 255)]), ('2nd', [(140, 225, 160), (215, 255, 200)]), ('3rd', [(215, 150, 255), (255, 195, 250)]), ('4th', [(255, 225, 60), (255, 250, 130)])] if p else [('1st', [(235, 235, 90), (190, 230, 90)]), ('2nd', [(250, 140, 180), (255, 200, 210)]), ('3rd', [(130, 200, 250), (200, 220, 255)]), ('4th', [(170, 130, 245), (215, 175, 255)])]
    for i, (t, c) in enumerate(R):
        x, y = i % 2 * 80, i // 2 * 48; tag(x, 160 + y, t, c)
        if p: clear(im, (x, 64 + y, x + 80, 112 + y)); put(im, (x + 10, y + 71, x + 70, y + 105), t, c, [((55, 20, 120), 2)], shadow=(1, 2, (55, 20, 120)), font=font, size=30)


HIT = {True: lambda a: (a.max(-1) < 175) | (a.max(-1) - a.min(-1) > 60), False: lambda a: (a.max(-1) < 118) | (a.max(-1) > 190) | (a.max(-1) - a.min(-1) > 70)}
HEAD = {True: lambda a: (a[..., 2] > a[..., 0] - 40) | (a.max(-1) < 190), False: lambda a: (a.max(-1) - a.min(-1) > 60) | (a.max(-1) < 140)}
T['DFGDATA_PARI:2#8'] = lambda im: results(im, 'DFGDATA_PARI')
T['DFGDATA_TEITO:2#8'] = lambda im: results(im, 'DFGDATA_TEITO')


def start(im, p):
    """Game Start!; Match (the program puts the number into the gap x 64-108) Start!"""
    hit = (lambda a: (a[..., 0] - a[..., 2] > 45) | (a.max(-1) < 120)) if p else lambda a: (a[..., 1] - a[..., 2] > 40) | (a.max(-1) < 170); edge = BROWN if p else (25, 45, 110)
    for r in ((28, 12, 232, 52), (30, 75, 64, 111), (108, 75, 182, 111)) if p else ((23, 14, 232, 50), (22, 77, 66, 111), (106, 77, 187, 111)): inside(im, r, hit, 2)
    if not p: inside(im, (14, 23, 241, 41), hit, 2)
    k = dict(ink=GOLD, rings=[(edge, 1.8)], shadow=(1, 2, edge), font=S if p else B); put(im, (34, 10, 222, 54), 'Game Start!', size=36, **k); put(im, (22, 78, 66, 108), 'Match', size=22, least=.7, **k); put(im, (110, 78, 184, 108), 'Start!', size=28, **k)


T['DFGDATA_PARI:2#10'] = lambda im: start(im, 1)
T['DFGDATA_TEITO:2#10'] = T['HANDATA_PARI:4#8'] = lambda im: start(im, 0)


@art('DFGDATA_PARI:2#0')
def _(im): inside(im, (2, 82, 119, 101), lambda a: (a[..., 0] - a[..., 1] > 70) | (a.max(-1) < 110), 1); put(im, (6, 82, 114, 102), 'Results', (204, 0, 0), [((60, 10, 10), .9)], font=S, size=22)


@art('DFGDATA_PARI:6#0', 'DFGDATA_TEITO:6#0')
def _(im):
    ink = 85, 68, 34; clear(im, (0, 186, 84, 216)); clear(im, (94, 186, 134, 216)); put(im, (0, 190, 83, 208), 'Name', ink, size=20, align='l'); put(im, (95, 190, 131, 208), 'Total', ink, size=17, least=.8)
    im.paste(im.getpixel((244, 200)), (195, 196, 244, 217)); put(im, (196, 195, 244, 217), 'Pass', ink, font=S, size=24)


@art('DFGDATA_PARI:8#0', 'DFGDATA_TEITO:8#0')
def _(im):
    c, e = [(205, 220, 245), (150, 200, 225)], (40, 20, 85)
    for r in ((62, 64, 106, 92), (32, 96, 56, 126), (62, 96, 90, 126)): clear(im, r)
    k = dict(rings=[(e, 1.6)], bold=.4, shadow=(1, 1, e)); put(im, (64, 68, 103, 88), 'Left', c, font=S, size=22, **k); put(im, (63, 100, 87, 120), 'pts', c, font=S, size=21, least=.6, **k)
    d = ImageDraw.Draw(im); d.rounded_rectangle((37, 100, 51, 119), 2, c[0], e, 2); d.polygon([(44, 104), (48, 109), (44, 115), (40, 109)], e)          # a playing card: "cards" has no room


@art('DFGDATA_PARI:10#0', 'DFGDATA_TEITO:10#0')
def _(im):
    L = Image.new('RGBA', (256, 64)); L.paste(im.crop((0, 0, 128, 64)), (0, 0)); L.paste(im.crop((0, 64, 128, 128)), (128, 0)); blue = lambda a: (a[..., 2] > a[..., 0] - 10) | (a.max(-1) < 125)
    inside(L, (40, 6, 216, 58), blue, 2); c, e = [(100, 235, 255), (60, 195, 240)], (25, 40, 60); k = dict(rings=[(e, 1.7)], shadow=(1, 1, e), font=C)
    put(L, (42, 7, 214, 30), 'Choose unneeded cards', c, size=20, **k); put(L, (62, 34, 200, 57), 'to give away', c, size=20, align='l', **k); im.paste(L.crop((0, 0, 128, 64)), (0, 0)); im.paste(L.crop((128, 0, 256, 64)), (0, 64))


# --- hanafuda ---------------------------------------------------------------------------------------------------------------------
HANDS = ['Five Brights', 'Four Brights', 'Rainy Four Brights', 'Three Brights', 'Moon Viewing', 'Flower Viewing', 'Boar-Deer-Butterfly', 'Animals', 'Red Ribbons', 'Blue Ribbons', 'Ribbons', 'Chaff', 'Dealer’s Right', 'Dealt Four', 'Four Pairs', 'Double Four']
INK = 51, 34, 51


@art('HANDATA_PARI:2#0')
def _(im): inside(im, (65, 3, 122, 20), dark(80), 1); put(im, (66, 3, 124, 21), 'Zoom', (40, 25, 15), size=17); plate(im, (20, 74, 82, 93), 'Round'); mon(im, (5, 103, 27, 119)); mon(im, (96, 103, 118, 119))


@art('HANDATA_PARI:2#1')
def _(im): plate(im, (45, 55, 107, 74), 'Round'); mon(im, (77, 15, 99, 31)); mon(im, (77, 104, 99, 120))


def plate(im, r, t): inside(im, r, dark(90), 2); put(im, r, t, (30, 20, 20), size=20, align='l')
def mon(im, r): inside(im, r, lambda a: a[..., 2] > a[..., 0] - 5, 2); put(im, (r[0], r[1] - 1, r[2] - 1, r[3] - 1), 'mon', (35, 70, 120), size=15, least=.6, low=2)


@art('HANDATA_PARI:2#4')
def _(im):
    im.paste((85, 102, 0, 0), (0, 0, 190, 24)); im.paste((*WHITE, 0), (0, 24, 190, 74)); put(im, (0, 1, 188, 23), 'Call koi-koi?', (85, 102, 0), size=22); im.putalpha(Image.fromarray(np.where(np.arange(256)[:, None] < 24, (np.array(im)[..., 3] > 120) * 255, np.array(im)[..., 3]).astype(np.uint8))); put(im, (4, 24, 124, 47), 'Koi-koi!', WHITE, size=24); put(im, (4, 48, 124, 71), 'Stop!', WHITE, size=24); clear(im, (0, 136, 256, 256))
    rows = [[(2, '5 Brights'), (2, '4 Brights'), (3, 'Rainy Four'), (2, '3 Brights')], [(3, 'Moon View'), (3, 'Flower View'), (3, 'Boar-Deer-\nButterfly')], [(2, 'Animals'), (2, 'Red\nRibbons'), (2, 'Blue\nRibbons'), (2, 'Ribbons')], [(2, 'Chaff'), (2, 'Dealer'), (2, 'Dealt\nFour'), (2, 'Four\nPairs')], [(3, 'Double\nFour'), (2, 'Total')]]
    for i, row in enumerate(rows):
        x = 0
        for n, t in row: put(im, (x + 1, 136 + 24 * i, x + 24 * n - 1, 160 + 24 * i), t, (136, 17, 0) if t == 'Total' else INK, [(WHITE, 1.3)], font=C, size=12 if '\n' in t else 17, least=.7, lead=.88, low=-1 if '\n' in t else 0); x += 24 * n


def table(im, x, y, w, h, columns, names):
    for i, t in enumerate(names): X, Y = x + i % columns * w, y + i // columns * h; inside(im, (X + 6, Y + 2, X + w - 6, Y + h - 2), dark(150), 1); put(im, (X + 3, Y + 1, X + w - 3, Y + h - 1), t, INK, font=C, size=18 if w > 80 else 14, least=.6)


T['HANDATA_PARI:2#6'] = T['HANDATA_PARI:2#7'] = lambda im: table(im, 0, 0, 96, 24, 2, [HANDS[i] for i in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)])
T['HANDATA_PARI:2#10'] = lambda im: [table(im, 0, y, 76, 20, 3, HANDS) for y in (0, 128)]


@art('HANDATA_PARI:2#8')
def _(im): clear(im, (0, 87, 24, 111)); put(im, (0, 88, 24, 110), 'mon', (34, 34, 102), [((255, 255, 170), 1.5)], size=17, least=.55, low=2)


@art('HANDATA_PARI:2#9')
def _(im):
    """D: the dealer's button"""
    im.paste((245, 245, 215, 255), (4, 4, 28, 26)); clear(im, (38, 0, 64, 48)); put(im, (4, 3, 28, 26), 'D', (34, 119, 34), size=25)
    put(im, (40, 2, 62, 22), 'D', (102, 51, 17), size=24); put(im, (40, 24, 62, 46), 'D', (34, 119, 34), [((245, 245, 200), 1.6)], size=24)


def call(im, box, t, ink, edge, deep, shine, **k): put(im, box, t, ink, [(edge, 3.4)], bold=1.5, shadow=(6, 6, deep), glow=(shine, 3, 3.5, 1.2), font=K, least=.74, **k)


@art('HANDATA_PARI:4#5')
def _(im):
    clear(im, (0, 0, *im.size)); V = 100, 15, 125
    call(im, (10, 6, 258, 92), 'Three Brights', [(255, 165, 60), (255, 240, 50), (190, 235, 20)], V, [(0, 100, 110), (90, 0, 0)], (170, 250, 250), size=72)
    call(im, (10, 118, 258, 204), 'Four Brights', [(185, 95, 255), (225, 120, 235), (255, 150, 130)], V, [(120, 40, 20), (0, 110, 60)], (225, 250, 140), size=72)
    call(im, (10, 230, 258, 316), 'Five Brights', [(255, 140, 50), (255, 215, 60), (255, 255, 235)], V, [(130, 20, 0), (70, 100, 0)], (120, 255, 215), size=72)
    call(im, (10, 404, 392, 492), 'Rainy Four Brights', [(255, 255, 255), (240, 215, 255), (235, 130, 250)], V, [(110, 0, 0), (0, 120, 0)], (235, 250, 150), size=76)
    L = Image.new('RGBA', (400, 100)); call(L, (12, 8, 380, 84), 'Double Four', [(255, 160, 100), (255, 225, 70), (190, 225, 80)], V, (90, 20, 130), (170, 250, 255), size=76); L = L.transpose(Image.ROTATE_270); im.alpha_composite(L, (394, 4))


@art('HANDATA_PARI:4#6')
def _(im): clear(im, (0, 0, 512, 130)); call(im, (14, 14, 382, 102), 'Overtime!', [(200, 150, 240), (255, 240, 235), (205, 155, 240)], (0, 35, 150), [(20, 90, 80), (100, 50, 50)], (255, 250, 120), size=96)


# --- menus ------------------------------------------------------------------------------------------------------------------------
@art('MAINMENU:2#2')
def _(im):
    violet, red, tan, rim = (88, 56, 152), (255, 51, 51), (204, 153, 102), (255, 210, 160)
    def item(x, y, w, t, c): clear(im, (x, y, x + w, y + 24)); L = Image.new('RGBA', im.size); put(L, (x + 5, y + 1, x + w - 11, y + 21), t, c, [(rim, 1.1)], font=S, size=21, least=.7); L.putalpha(L.getchannel('A').point(lambda v: 255 * (v > 110))); im.alpha_composite(L)
    for i, t in enumerate(('Online Games', 'Offline Games')): [item(0, 72 * i + 24 * j, 160, t, c) for j, c in enumerate((violet, red, tan))]
    for i, c in enumerate((violet, red)): item(0, 144 + 24 * i, 160, 'Register Character', c); item(128 * i, 192, 128, 'Home Page', c); item(128 * i, 216, 128, 'File Recovery', c)


@art('ADV_SELECT:2#0')
def _(im):
    brown = lambda a: a[..., 0] - a[..., 2] > 25; ink = 102, 51, 17
    for r in ((78, 134, 127, 156), (193, 134, 256, 156), (75, 222, 80, 240)): inside(im, r, brown, 1)
    put(im, (79, 136, 126, 155), 'Left', ink, size=18); put(im, (195, 136, 253, 155), 'blocks', ink, size=18, least=.8)


WORDS = [(0, 0, 125, 'Search by stamp'), (0, 1, 125, 'Telegram by stamp'), (0, 2, 125, 'View by stamp'), (0, 3, 125, 'Remove stamp'), (0, 4, 125, 'Delete by stamp'), (128, 0, 222, 'By stamp'), (128, 1, 205, 'By name'), (128, 2, 228, 'By swaps'), (128, 3, 188, 'By date'), (128, 4, 238, 'By Net Depth'),
         (0, 5, 134, 'Copy all cards'), (0, 6, 120, 'Move all cards'), (0, 7, 151, 'Remove all stamps'), (0, 8, 120, 'Delete all cards'), (152, 5, 191, 'Order'), (152, 6, 191, 'All'), (152, 7, 191, 'Switch'), (193, 5, 232, 'Telegram'), (193, 6, 232, 'Search'), (193, 7, 232, 'Note'), (193, 8, 232, 'View'),
         (0, 9, 70, 'Solo'), (72, 9, 168, 'Network'), (193, 9, 236, 'Copy'), (0, 10, 39, 'Rm.'), (41, 10, 102, 'People'), (104, 10, 159, 'Close'), (193, 10, 232, 'Move'), (0, 11, 116, 'Room members'), (132, 11, 151, 'F'), (152, 11, 171, 'x'), (172, 11, 191, 'ppl'), (199, 11, 238, 'Yes'), (132, 12, 191, 'Updated'), (192, 12, 247, 'No')]


@art('ADV_SELECT:2#2')
def _(im):
    ink = 102, 51, 17; im.paste((*ink, 0), (239, 0, 256, 34))
    for x, r, x1, t in WORDS: y = 20 * r + (0 if r < 12 else -1); im.paste((*ink, 0), (x, y, x1 + 1, min(256, y + 20 - (r == 11 and 128 < x < 192)))); put(im, (x + 1, y + 1, x1, y + 17), t, ink, size=17, align='l', bold=.35 if t in ('Telegram', 'ppl') else 0, font=C if t in ('Telegram', 'ppl') else B, least=.66)
    d = ImageDraw.Draw(im); d.rounded_rectangle((242, 1, 253, 14), 1, None, ink, 2); d.rectangle((245, 5, 250, 5), ink); d.rectangle((245, 9, 250, 9), ink)          # cards and telegrams: a card and an envelope, "cards" has no room
    d.rectangle((240, 18, 254, 28), None, ink, 2); d.line((241, 19, 247, 24, 253, 19), ink, 2)


@art('ADV_SELECT:2#3')
def _(im):
    for y in 0, 46:
        for x, t in ((36, 'New\nFile'), (82, 'New\nStart')): c = tile(im, (x + 3, y + 3, x + 43, y + 41)); inside(im, (x + 1, y + 1, x + 45, y + 45), lambda a: a.min(-1) > 160, 1); im.paste((*c, 255), (x + 3, y + 3, x + 43, y + 42)); put(im, (x + 3, y + 2, x + 43, y + 42), t, WHITE, font=S, size=21, lead=.92)


def tile(im, r): a = np.array(im.crop(r))[..., :3].reshape(-1, 3); a = a[a.min(-1) < 130]; u, n = np.unique(a, axis=0, return_counts=True); return tuple(int(v) for v in u[n.argmax()])


def diamonds(im):
    """the pattern of the banner without its lettering: diamonds of 64 x 64 dots, their halves and the triangles between them each in one colour"""
    a = np.array(im); y, x = np.mgrid[:64, :256]; c = (x + 32) // 64; part = np.where(np.abs(x - c * 64) < 32 - np.abs(y + .5 - 32), 2 + c, 0) * 2 + (y > 31); ok = a[..., :3].min(-1) > 170
    for i in np.unique(part): m = part == i; a[m] = np.median(a[m & ok], 0)
    return Image.fromarray(a)


@art('BANNER:0#1')
def _(im):
    L = Image.new('RGBA', (256, 64)); L.paste(im.crop((0, 0, 128, 64)), (0, 0)); L.paste(im.crop((0, 64, 128, 128)), (128, 0)); L.paste(diamonds(L))
    put(L, (12, 8, 244, 56), 'Tournament On!', [(255, 110, 120), (255, 130, 50), (255, 235, 60)], [((130, 10, 20), 2.6)], font=S, size=44, least=.72); im.paste(L.crop((0, 0, 128, 64)), (0, 0)); im.paste(L.crop((128, 0, 256, 64)), (0, 64))


# --- files ------------------------------------------------------------------------------------------------------------------------
FILES = 'ADV_SELECT.CSD BANNER.CNK DFGDATA_PARI.CNK DFGDATA_TEITO.CNK HANDATA_PARI.BP1 HANDATA_TEITO.BP1 MAINMENU.CSD MJDATA_TEITO.CNK MJSPDATA_TEITO.CNK'.split() + sorted({k.split(':')[0] + '.CNK' for k in T if k[:2] == 'HK'})


def move(d, places):
    """sprites of the CSBD chunk to other places of the screen: {(x, y): (new x, new y)}"""
    C = on_pics.chunks(d); i = next(i for i, c in enumerate(C) if c[0] == b'CSBD'); _, p, z = C[i]; assert C[i + 1][0] == b'CPRS'
    x = bytearray(prs.unpack(d[p + 16:p + 8 + z])); N = {struct.pack('<2f', *a): struct.pack('<2f', *b) for a, b in places.items()}; seen = set()
    for o in range(0, len(x) - 7, 4):
        if (k := bytes(x[o:o + 8])) in N and o not in seen: x[o:o + 8] = N[k]; seen |= {o + 4}
    assert seen, places; q = prs.pack(bytes(x)); assert prs.unpack(q)[:len(x)] == x; b = struct.pack('<2I', len(x), len(q)) + q; b += bytes(-len(b) % 4); return d[:p + 4] + struct.pack('<I', len(b)) + b + d[p + 8 + z:]


def pictures(read, only=''):
    src = {}
    for n in T: f = next(f for f in FILES if f.split('.')[0] == n.split(':')[0]); src.setdefault(f, []).append(n)
    old = {f: read(f) for f in FILES if only in f or f in src and not only}; P = {f: on_pics.Pics(f, d) for f, d in old.items()}; new = {}
    for f, N in src.items():
        if f not in P: P[f] = on_pics.Pics(f, read(f))
        for n in N: a = P[f].S[n.split(':')[1]]; im = Image.fromarray(a.copy()); T[n](im); new[a.shape, a.tobytes()] = np.array(im)
    out = {}
    for f, d in old.items():
        for k, a in P[f].S.items():
            if (b := new.get((a.shape, a.tobytes()))) is not None: P[f].S[k] = b
        d = P[f].done(); s = f.split('.')[0]; out[f] = move(d, MOVE[s]) if s in MOVE else d; assert out[f] != old[f], f
    return out


if __name__ == '__main__':
    import ex; from gdi import Gdi
    g = Gdi(ex.disc('ont')); os.makedirs(ROOT + '/work/ons', exist_ok=True); seen = set(); only = sys.argv[1] if len(sys.argv) > 1 else ''
    for f, d in pictures(g.read, only).items():
        a, b = on_pics.Pics(f, g.read(f)), on_pics.Pics(f, d)
        for k in a.S:
            p, q = a.S[k], b.S[k]
            if np.array_equal(p, q) or p.tobytes() in seen: continue
            seen.add(p.tobytes()); z = 3 if max(p.shape) < 300 else 1; s = Image.new('RGB', (p.shape[1] * 2 * z + 8, p.shape[0] * z), (70, 90, 120))
            for i, v in enumerate((p, q)): v = Image.fromarray(v).resize((p.shape[1] * z, p.shape[0] * z), Image.NEAREST); s.paste(v, (i * (v.width + 8), 0), v)
            s.save(ROOT + '/work/ons/seta-%s-%s.png' % (f.split('.')[0], k.replace('#', '_')))
        print(f, len(g.read(f)), '->', len(d))
