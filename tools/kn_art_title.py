"""Kinematron: title sign, messages of the start screens, sample sentences, name stamps and artist credits in English.
pictures(read) -> {file: bytes}; run it: check sheets work/kns/title-*.png + check that nothing outside the text places changed"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import og_adc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); IMG = 'LH_MAILER/IMAGE/%s.PVR'
R, B, A, D = (ROOT + '/fonts/' + f for f in ('MPLUSRounded1c-Medium.ttf', 'MPLUSRounded1c-ExtraBold.ttf', 'AsapCondensed-Medium.ttf', 'DMSerifDisplay-Regular.ttf'))
Q = 6; WHITE, BLACK = (255, 255, 255), (0, 0, 0)


# --- drawing ---
def mask(size, t, x, base, font=R, z=20, xs=1.0, sw=0, align='l'):
    """coverage (0..1) of a line of text; x = left edge, middle or right edge of its ink"""
    f = ImageFont.truetype(font, z * Q); b = f.getbbox(t, anchor='ls'); w, h = b[2] - b[0], b[3] - b[1]; p = 6 * Q
    L = Image.new('L', (w + 2 * p, h + 2 * p)); ImageDraw.Draw(L).text((p - b[0], p - b[1]), t, font=f, fill=255, anchor='ls')
    L = L.resize((max(1, round(L.width * xs)), L.height), 1); w = L.width - 2 * p * xs
    if sw: L = L.filter(ImageFilter.MaxFilter(3)); L = Image.fromarray(grow(np.asarray(L) / 255, sw * Q))
    X = round(x * Q - p * xs - {'l': 0, 'c': w / 2, 'r': w}[align]); Y = round(base * Q) - p + b[1]
    C = Image.new('L', (size[0] * Q, size[1] * Q)); C.paste(L, (X, Y)); return np.asarray(C.resize(size, Image.BOX)) / 255


def grow(m, r):
    """mask made wider by a round pen of radius r"""
    f = np.fft.rfft2; h, w = m.shape; y, x = np.mgrid[:h, :w]; y, x = np.minimum(y, h - y), np.minimum(x, w - x)
    return ((np.fft.irfft2(f(m > .5) * f(x * x + y * y <= r * r), (h, w)) > .5) * 255).astype(np.uint8)


def over(a, m, c):
    """colour c with coverage m over the RGBA array a"""
    m = m[..., None]; al = a[..., 3:] / 255.; o = m + al * (1 - m); rgb = np.where(o > 0, (np.array(c) * m + a[..., :3] * al * (1 - m)) / np.maximum(o, 1e-6), a[..., :3])
    a[:] = np.round(np.concatenate([rgb, o * 255], 2)).astype(np.uint8)


def fit(t, w, font, z, low=.72):
    """(size, width factor) at which t is at most w wide"""
    n = ImageFont.truetype(font, 100).getbbox(t); k = w / ((n[2] - n[0]) * z / 100); assert k >= low, (t, w, k); return z, min(1, k)


def line(a, t, box, base, font=R, z=21, fill=BLACK, edge=None, sw=0, align='c', axis=None):
    """one line inside box (x0, x1); outline included"""
    x0, x1 = box; z, xs = fit(t, x1 - x0 - 2 * sw - 1, font, z); x = axis or {'l': x0 + sw, 'c': (x0 + x1) / 2, 'r': x1 - sw}[align]; s = a.shape[1], a.shape[0]
    if edge: over(a, mask(s, t, x, base, font, z, xs, sw, align), edge)
    over(a, mask(s, t, x, base, font, z, xs, 0, align), fill)


# --- messages: transparent sheet, lettering with a light outline ---
def messages(L, font, fill, z=21):
    """L: (y0, y1, [(x0, x1, align, text)]); y0..y1 = ink rows of the Japanese line"""
    def op(a):
        for y0, y1, P in L:
            for x0, x1, al, t in P: r = a[max(0, y0 - 1):y1 + 1, max(0, x0 - 3):x1 + 3]; r[:] = (255, 255, 255, 0)
        for y0, y1, P in L:
            for x0, x1, al, t in P: line(a, t, (x0, x1), y0 + 20, font, z, fill, WHITE, 2, al)
    return op


one = lambda y0, y1, x0, x1, t, al='c': (y0, y1, [(x0, x1, al, t)])
T03 = [one(2, 28, 46, 431, 'No memory card is inserted.'), one(32, 60, 0, 483, 'System data cannot be saved.'), one(61, 89, 48, 430, 'Start Flower Division Mail anyway?'),
       one(90, 117, 2, 387, 'Please insert a memory card'), one(125, 153, 88, 306, 'into the controller.'), one(154, 182, 8, 489, 'Loading the system file from port A,'),
       (183, 211, [(48, 196, 'r', 'Expansion Socket'), (229, 447, 'l', '. Please wait.')]), one(214, 241, 57, 445, 'Do not turn the power off or'), one(243, 271, 105, 395, 'remove the memory card.'),
       one(274, 301, 64, 423, 'The file could be damaged.'), one(304, 331, 17, 402, 'No memory card is inserted.'), one(334, 361, 40, 377, 'The minigame cannot be'), one(364, 391, 13, 399, 'downloaded to a memory card.'),
       one(393, 421, 2, 411, 'Please insert a memory card.'), one(422, 450, 122, 269, 'Save your data'), one(451, 479, 10, 367, 'to the memory card?'), one(482, 510, 4, 459, 'The file was loaded successfully.')]
T04 = [one(0, 28, 0, 468, 'Saving the minigame data to'), (32, 58, [(64, 238, 'r', 'Expansion Socket'), (267, 416, 'l', '. Please wait.')]), one(61, 88, 50, 446, 'Do not turn the power off or'), one(90, 118, 98, 396, 'remove the memory card.'),
       one(120, 148, 62, 409, 'The data could be damaged.'), one(150, 178, 30, 450, 'To save the minigame data,'), (180, 208, [(0, 177, 'r', 'you still need'), (256, 478, 'l', 'more free blocks.')]),
       one(211, 238, 54, 426, 'Use another memory card'), one(240, 268, 53, 425, 'or free up some blocks.'), one(269, 296, 0, 394, 'Download the minigame'), one(298, 327, 58, 332, 'to which memory card?'),
       one(329, 357, 0, 394, 'Choose a memory card.'), one(426, 455, 0, 498, 'An error occurred while loading the file.'), one(456, 486, 0, 498, 'The file could not be loaded.')]
T05 = [one(42, 69, 0, 434, 'An error occurred while saving.'), one(70, 98, 92, 336, 'Please save again.'), one(100, 129, 0, 290, 'The system file was'), one(131, 158, 34, 253, 'saved successfully.'),
       one(160, 188, 0, 410, 'This software uses the date and time.'), one(195, 223, 60, 350, 'Please check that the'), one(229, 256, 12, 400, 'date and time are set correctly.'), one(259, 288, 2, 254, 'Do you really want to quit?'),
       one(293, 321, 96, 472, 'The network settings are missing'), one(323, 350, 102, 462, 'or incorrect. Turn the power off'), one(352, 380, 96, 472, 'and set up the network again'), one(382, 410, 102, 464, 'in Dream Passport.')]
QUIT = [(1, 'Do you really want to quit?'), (2, 'Must you truly leave us?'), (3, 'Are you sure about quitting?'), (4, 'Are you really leaving?'), (5, 'Ya really gonna quit?'), (6, 'You really done?'), (7, 'Are you reeeally finished?'), (8, 'Really quit?')]


def buttons(a):
    for i, t in enumerate(('Yes', 'Yes', 'Yes', 'No', 'No', 'No')):
        for x0, x1, c, s in ((10, 111, 62.5, t), (133, 236, 185.5, 'Save' if i < 3 else "Don't Save")):
            y = 32 * i + 6; r = a[y:y + 19, x0:x1]; r[:] = mode(r); line(a, s, (x0, x1), 32 * i + 22.5, R, 20, WHITE if i % 3 == 2 else (16, 16, 16), axis=c)


def mode(r): v, n = np.unique(r.reshape(-1, r.shape[-1]), axis=0, return_counts=True); return v[n.argmax()]


def menu(a):
    """main menu, normal and chosen: the plates are the same in every row, so a row without lettering cleans them"""
    for x in (0, 216):
        clean = a[362, x + 49:x + 190].copy()
        a[[192, 193, 198, 199], x + 52:x + 186] = 255
        for y0, y1, L in ((8, 64, ((29, 'Send &'), (57, 'Receive Mail'))), (88, 144, ((109, 'Read &'), (137, 'Write Mail'))), (169, 192, ((187, 'View Stamps'),)), (200, 223, ((217, 'View Letter Paper'),)),
                          (248, 304, ((269, 'Memory Card'), (297, 'Data'))), (328, 356, ((349, 'Quit'),))):
            r = a[y0:y1, x + 49:x + 190]; hit = ((r[..., 0] > 150) & (r[..., 1] < 235)) | (np.abs(r[..., :3].astype(int) - clean[:, :3]).sum(-1) > 12); hit &= np.arange(141) < 138; r[hit] = np.broadcast_to(clean, r.shape)[hit]
            for b, t in L:
                z, xs = fit(t, 126, R, 19, .6) if len(t) < 14 else fit(t, 129, A, 19); f = R if len(t) < 14 else A; m = mask((512, 512), t, x + 52, b, f, z, xs, .25)
                if not x: over(a, np.roll(m, (1, 1), (0, 1)), (204, 255, 238))
                over(a, m, (255, 51, 51))


def warning(a):
    a[208:424, 44:470] = (255, 250, 222, 255); a[72:184, 186:328] = (115, 0, 0, 255); line(a, 'CAUTION', (190, 324), 145, D, 44, (255, 250, 222), axis=257)
    for i, t in enumerate(('To use Kinematron Flower Division Mail,', 'you need a connection to the Internet.', 'Besides the telephone charges, you pay', 'provider fees (Isao.net numbers that begin', 'with 0990 are Dial Q2 calls, billed at 10 yen',
                           'per 3 minutes on top of telephone charges).', '', '(KIDS course: telephone charges only)', 'Please be careful not to overuse the Internet.')):
        if t: over(a, mask((512, 512), t, 256, 233 + 22.5 * i, R, 21, .8, 0, 'c'), BLACK)


def replay(a):
    red = (238, 17, 85)
    def flat(x0, y0, x1, y1): a[y0:y1, x0:x1] = mode(a[y0:y1, x0:x1])
    flat(96, 0, 247, 23); line(a, 'Play Speed', (96, 247), 20, B, 23, red, align='l')
    for x0, x1, t, c in ((96, 161, 'Slow', (153, 136, 187)), (332, 397, 'Fast', (238, 102, 17))): flat(x0 + 1, 27, x1, 47); line(a, t, (x0, x1), 44, B, 21, c)
    for i in range(6): y = 32 * i + 96; flat(16, y + 5, 124, y + 26); line(a, "Don't Play" if i % 2 else 'Play', (14, 126), y + 22.5, B, 20, WHITE if i < 2 else (136, 170, 238), axis=70)
    flat(162, 113, 447, 137); line(a, 'Play the sound mail?', (162, 447), 132, B, 22, red)
    messages([one(289, 316, 0, 274, 'Added to the address book.'), one(319, 346, 15, 270, 'The address book is'), one(354, 382, 0, 295, 'full. You cannot add'), one(388, 415, 16, 272, 'any more addresses.'),
              one(419, 447, 0, 356, 'The mail address is wrong.'), one(454, 482, 57, 300, 'Please enter it again.')], R, BLACK)(a)


# --- sample sentences: strips of 36 rows every 38; the words of the program's own texts ---
def sentences():
    E = [l.rstrip('\n').split('\t')[::2] for l in open(ROOT + '/text/kn/exe.tsv', encoding='utf8') if l[0] != '#' and '089054' <= l[:6] <= '089fc4']
    E = [t for _, t in E]; E.insert(E.index("Let's give today our best!!"), 'How are things?');          # this one is drawn twice
    k = E.index('Merry Christmas!!'); E.insert(k, None); k = E.index('Good work. How was the match?') + 1; E[k:k] = [None, None]          # already English: left alone
    o = {}
    for g, n, last in (('A', 5, 7), ('O', 5, 8), ('S', 4, 1)):
        for i in range(1, n + 1): c = last if i == n else 13; o['SAM_%s%d' % (g, i)] = E[:c]; E = E[c:]
    assert not E; return o


def strips(L):
    def op(a):
        for i, t in enumerate(L):
            if t is None: continue
            r = a[38 * i + 1:38 * i + 35, :512]; r[..., :3][r[..., 3] > 0] = 255; line(a, t, (2, 505), 38 * i + 26, B, 23, (49, 41, 41), align='l')
    return op


# --- name stamps ---
NAMES = ['Iris', 'Kanna Kirishima', 'Sakura Shinguji', 'Sumire Kanzaki', 'Maria Tachibana', 'Leni Milchstrasse', 'Kohran Li', 'Orihime Soletta']


def arc(size, t, cx, cy, rx, ry, font, z, xs=1.0, track=0.0, up=False):
    """text along an ellipse: under it (tops to the centre), or with up over it; rx, ry = baseline"""
    q = 8; f = ImageFont.truetype(font, z * q); C = Image.new('L', (size[0] * q, size[1] * q)); u = np.linspace(-1.5, 1.5, 6001); s = np.cumsum(np.hypot(rx * np.cos(u), ry * np.sin(u)) * (u[1] - u[0])); s -= s[3000]
    W = [f.getlength(c) * xs / q + track for c in t]; at = -(sum(W) - track) / 2
    for c, w in zip(t, W):
        g = Image.new('L', (3 * z * q, 3 * z * q)); ImageDraw.Draw(g).text((g.width // 2, g.height // 2), c, font=f, fill=255, anchor='ms'); n = round(g.width * xs); g = g.resize((n + n % 2, g.height), 1)
        v = np.interp(at + (w - track) / 2, s, u); at += w; tilt = np.degrees(np.arctan2(ry * np.sin(v), rx * np.cos(v))); big = Image.new('L', (3 * z * q, 3 * z * q)); big.paste(g, ((big.width - g.width) // 2, 0)); big = big.rotate(-tilt if up else tilt, 2)
        P = Image.new('L', C.size); P.paste(big, (round((cx + rx * np.sin(v)) * q) - big.width // 2, round((cy + (-1 if up else 1) * ry * np.cos(v)) * q) - big.height // 2)); C = ImageChops.lighter(C, P)
    return np.asarray(C.resize(size, Image.BOX)) / 255


def stamp(name, small):
    def op(a):
        h, w = a.shape[:2]; y, x = np.mgrid[:h, :w]; cx, cy, rx, ry = (80.5, 56, 51, 46) if small else (64, 62, 50, 46); z, k = (11, .9) if len(name) < 16 else (11, .84)
        m = arc((w, h), name, cx, cy, rx + 9.5, ry + (10.5 if small else 11), B, z, k, .3); out = ((x - cx) / (rx + 1.2)) ** 2 + ((y - cy) / (ry + 1.2)) ** 2 > 1; low = (y > cy + 26) & (y < cy + 64) & (abs(x - cx) < 64) & (x > 1) & (x < 149)
        if small: a[out & low & (y < 114)] = (255, 255, 255, 255); over(a, m, (255, 0, 0)); return
        red = 1 - a[..., 1] / 255.; red[a[..., 3] == 0] = 0; red[out] = 0; f = np.asarray(Image.fromarray(np.round(np.maximum(red, m) * 255).astype(np.uint8)).resize((w * 4, h * 4), 1)) / 255
        halo = np.asarray(Image.fromarray(grow(f, 15)).resize((w, h), Image.BOX)); n = np.zeros_like(a); n[..., :3] = 255; n[..., 3] = halo; keep = np.maximum(red, m); n[..., 1:3] = np.round(255 * (1 - keep))[..., None]; n[..., 3] = np.maximum(n[..., 3], np.round(keep * 255)); a[low & out] = n[low & out]
    return op


# --- artist credits on letter paper ---
def credit(a, x, y, w, who, dy, dx):
    """the Japanese line (ink x..x+w, rows y..y+12) goes: colours from around it, grain of the paper from dy rows above or dx columns to the right"""
    r = slice(y - 16, y + 20), slice(x - 8, x + w + 8); s = a[r][..., :3].astype(float); lum = s.max(-1); hit = lum < np.minimum(np.median(lum) * .8, 150); hit[:15] = hit[28:] = False; hit[:, :7] = hit[:, w + 9:] = False; hit = np.asarray(Image.fromarray(hit).convert('L').filter(ImageFilter.MaxFilter(5))) > 0
    K = np.exp(-np.arange(-12, 13) ** 2 / 18.); K /= K.sum()
    def blur(p):
        p = np.pad(p, ((12, 12), (12, 12), (0, 0)), 'reflect')
        for ax in (0, 1): p = np.apply_along_axis(np.convolve, ax, p, K, 'valid')
        return p
    g = np.repeat((~hit)[..., None], 3, 2).astype(float); low = blur(s * g) / np.maximum(blur(g), 1e-3); far = a[r[0].start - dy:r[0].stop - dy, r[1].start + dx:r[1].stop + dx, :3].astype(float); grain = far - blur(far) if dx else np.roll(np.where(g > 0, s - low, 0), dy, 0); s[hit] = np.clip(low + grain, 0, 255)[hit]; a[r][..., :3] = np.round(s)
    over(a, mask((a.shape[1], a.shape[0]), 'Art: ' + who, x, y + 10, R, *fit('Art: ' + who, w, R, 12)), (10, 10, 10))


# --- the sign of the title ---
def deco(w, h, q=8):
    """KINEMATRON as a signboard of the twenties: heavy strokes, stencil cuts, round dots; the lines swell to the middle like the plate -> coverage h x w"""
    W = 11.5; H = 72; G = []; e1 = 2.0        # e1 = width of a cut
    def glyph(width):
        im = Image.new('L', (round(width * q) + q, H * q)); d = ImageDraw.Draw(im); G.append((im, width))
        return (lambda pts, v=255: d.polygon([(x * q, y * q) for x, y in pts], fill=v), lambda x0, y0, x1, y1, v=255: d.rectangle((x0 * q, y0 * q, x1 * q - 1, y1 * q - 1), fill=v), lambda x0, y0, x1, y1, v=255: d.ellipse((x0 * q, y0 * q, x1 * q - 1, y1 * q - 1), fill=v))
    def en(): p, r, e = glyph(36); r(0, 0, 11, H); r(25, 0, 36, H); p([(0, 0), (11, 0), (25, 47), (25, 72), (11, 27), (11, 40), (0, 40)]); p([(25 - e1, 40), (25, 47), (25, 72), (25 - e1, 65.5)], 0)
    p, r, e = glyph(34); r(0, 0, W, H); p([(W + e1, 44), (W + e1, 27), (20, 0), (33, 0), (24.5, 33)]); p([(15, 47.5), (25, 36.5), (34, 72), (21.5, 72)])
    p, r, e = glyph(W); r(0, 0, W, H)
    en()
    p, r, e = glyph(26); r(0, 0, W, H); r(0, 0, 26, 13); r(0, 59, 26, H); r(W + e1, 30, 23.5, 42)
    p, r, e = glyph(45); r(0, 0, 10.5, H); r(34.5, 0, 45, H); p([(0, 0), (12.5, 0), (22.5, 32), (32.5, 0), (45, 0), (26.5, 60), (18.5, 60)]); r(0, 0, 10.5, H); r(34.5, 0, 45, H)
    p, r, e = glyph(36); e(0, 0, 36, 60); r(0, 30, 36, H); e(11.5, 13, 24.5, 53, 0); r(11.5, 33, 24.5, H, 0); e(12.5, 36, 23.5, 53)
    p, r, e = glyph(32); r(0, 0, 32, 13); r(10.25, 0, 21.75, H)
    p, r, e = glyph(34); r(0, 0, W, H); e(2, 0, 33.5, 42); r(W, 0, 17.75, 42); e(10, 12.5, 22, 29.5, 0); r(W, 12.5, 16, 29.5, 0); p([(W + e1, 42 + e1), (24, 42), (34, 72), (21.5, 72), (W + e1, 46)])
    p, r, e = glyph(37); e(0, 0, 37, H); e(11.5, 13, 25.5, 59, 0)
    en(); gap = 4.4; C = Image.new('L', (round((sum(x for _, x in G) + gap * (len(G) - 1)) * q), H * q)); x = 0
    for im, wd in G: C.paste(im.crop((0, 0, round(wd * q), H * q)), (round(x * q), 0)); x += wd + gap
    C = np.asarray(C.resize((w * q, H * q), 1)); u = np.linspace(-1, 1, w * q); top, low = 21 * q * u ** 2, h * q - 10 * q * u ** 2
    Y = np.arange(h * q)[:, None]; v = (Y - top) / (low - top) * H * q; o = np.where((v >= 0) & (v < H * q), C[np.clip(v, 0, H * q - 1).astype(int), np.arange(w * q)[None]], 0); return np.asarray(Image.fromarray(o.astype(np.uint8)).resize((w, h), Image.BOX)) / 255


def plain(a, rects, field, dirty):
    """sign without lettering: smooth colour fitted to the clean dots of the field"""
    h, w = a.shape[:2]; y, x = np.mgrid[:h, :w]; Z = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in rects: Z[y0:y1, x0:x1] = True
    bad = np.asarray(Image.fromarray(dirty(a[..., :3].astype(int)) & Z).convert('L').filter(ImageFilter.MaxFilter(7))) > 0; bad &= Z; X, Y = x / 256 - 1, y / 256 - 1; V = np.stack([X * 0 + 1, X, Y, X * X, X * Y, Y * Y], -1); f = Z & ~bad
    for c in range(3): k = np.linalg.lstsq(V[f], a[f][:, c].astype(float), rcond=None)[0]; a[bad, c] = np.clip(np.round(V[bad] @ k), 0, 255)


def raised(a, m, fill, light, dark, inset=False):
    s = lambda dx, dy: np.roll(m, (dy, dx), (0, 1)); o, i = np.clip(s(1, 1) - m, 0, 1), np.clip(m - s(1, 1), 0, 1)
    if inset: over(a, np.clip(s(-1, -1) - m, 0, 1), dark); over(a, np.clip(s(1, 1) - m, 0, 1) * .6, light); over(a, m, fill)
    else: over(a, np.clip(s(-1, -1) - m, 0, 1) * .5, light); over(a, o, dark); over(a, m, fill); over(a, i * .7, light)


def sign(a):
    red = lambda p: p[..., 1] > 45; yellow = lambda p: p[..., 1] < 175
    plain(a, [(76, 150, 437, 224), (192, 127, 320, 148)], None, yellow); dark = lambda p: (p[..., 1] > 14) | (p[..., 0] < 105)
    plain(a, [(162, 92, 200, 120), (200, 86, 312, 113), (312, 92, 350, 121)], None, dark); plain(a, [(174, 254, 338, 294)], None, dark); s = 512, 512
    m = np.zeros((512, 512)); m[133:228, 82:432] = deco(350, 95); raised(a, m, (140, 0, 20), (205, 10, 30), (45, 12, 0))
    Y, L, K = (222, 214, 0), (190, 0, 25), (45, 0, 0); raised(a, arc(s, 'SAKURA WARS', 256, 470, 365, 361, R, 24, .8, 4.2, True), Y, L, K, True)
    raised(a, mask(s, 'Flower Division Mail', 257, 282, R, *fit('Flower Division Mail', 162, R, 25, .6), .15, 'c'), Y, L, K, True)


# --- list of the work: name -> (function, places that may change) ---
def jobs():
    J = {'M_TITLE00': (sign, [(74, 126, 440, 230), (160, 84, 352, 122), (172, 252, 342, 296)]), 'TITLE02C': (buttons, [(9, 0, 112, 192), (132, 0, 237, 192)]), 'T_IROGAE': (menu, [(48, 0, 192, 360), (264, 0, 408, 360)]),
         'WARN_01': (warning, [(44, 208, 470, 424), (186, 72, 328, 184)]), 'SR_MESSAGE': (replay, [(96, 0, 398, 48), (14, 96, 126, 288), (160, 112, 448, 138), (0, 288, 359, 484)])}
    for n, L, f, c in (('TITLE03C4', T03, R, BLACK), ('TITLE04C4', T04, B, (238, 17, 85)), ('TITLE05C4', T05, R, BLACK)): J[n] = messages(L, f, c, 19 if f == B else 21), [(max(0, x0 - 3), max(0, y0 - 1), x1 + 3, y1 + 1) for y0, y1, P in L for x0, x1, _, _ in P]
    for i, t in QUIT: J['TITLE05_%d' % i] = messages([one(0, 28, 0, 261, t, 'l')], R, BLACK), [(0, 0, 264, 29)]
    for n, L in sentences().items(): J[n] = strips(L), [(0, 0, 512, 512)]
    for i, n in enumerate(NAMES): J['STAMP/STAMP%d' % (28 + i)] = stamp(n, False), [(0, 86, 128, 128)]; J['STAMP/STAMP%dS' % (28 + i)] = stamp(n, True), [(2, 80, 148, 118)]
    return J


def load(d): t = d.find(b'PVRT'); return t, og_adc.tex(d, t)


CREDIT = {**{n: (48, 412, 111, 'Yukihisa Fujita', 0, 130) for n in range(43, 51)}, **{75 + i: (278 - d, 417, 111, 'Hidenori Matsubara', 14, 0) for i, d in enumerate((98, 50, 0, 23, 23, 50, 0, 0))}}


def pictures(read):
    out = {}
    def put(n, d, t, a): b = bytearray(d); og_adc.encode(b, t, a); assert len(b) == len(d); out[IMG % n] = bytes(b)
    for n, (f, _) in jobs().items(): d = read(IMG % n); t, a = load(d); a = a.copy(); f(a); put(n, d, t, a)
    for n, c in CREDIT.items():
        d = read(IMG % ('LETTER/LETTER%02dB' % n)); t, a = load(d); b = a.copy(); credit(b, *c); put('LETTER/LETTER%02dB' % n, d, t, b)
        half = lambda p: np.asarray(Image.fromarray(p[16:496, :, :3]).resize((160, 120), 1)).astype(int)          # the small paper is the big one, shrunk
        d = read(IMG % ('LETTER/LETTER%02dS' % n)); t, s = load(d); s = s.copy(); s[:120, :160, :3] = np.clip(s[:120, :160, :3] + half(b) - half(a), 0, 255); put('LETTER/LETTER%02dS' % n, d, t, s)
    return out


if __name__ == '__main__':
    import ex; from gdi import Gdi
    g = Gdi(ex.disc('kn')); new = pictures(g.read); J = jobs(); P = {}; bad = []
    for f, d in new.items():
        n = re.search('IMAGE/(.*).PVR', f)[1]; o, a = load(g.read(f))[1], load(d)[1]; P[n] = o, a
        if n not in J: x, y, w = CREDIT[int(n[13:15])][:3]; J[n] = None, [(x - 3, y - 3, x + w + 3, y + 15) if n[-1] == 'B' else (x * 5 // 16 - 3, (y - 16) // 4 - 3, (x + w) * 5 // 16 + 4, (y - 2) // 4 + 3)]
        if d[d.find(b'PVRT') + 9] != 3:
            m = (o != a).any(-1)
            for x0, y0, x1, y1 in J[n][1]: m[y0:y1, x0:x1] = False
            if m.any(): bad.append((n, np.argwhere(m).min(0), np.argwhere(m).max(0), m.sum()))
    bad and print("OUTSIDE", bad)
    def sheet(name, L, crop=None, k=1, cols=1):
        T = []
        for n in L:
            q = []
            for a in P[n]: im = Image.fromarray(a); im = im.crop(crop) if crop else im; c = Image.new('RGB', im.size, (90, 110, 90)); c.paste(im, (0, 0), im); q.append(c.resize((im.width * k, im.height * k), 0))
            t = Image.new('RGB', (2 * q[0].width + 6, q[0].height + 6), (255, 255, 0)); t.paste(q[0], (0, 0)); t.paste(q[1], (q[0].width + 4, 0)); T.append(t)
        S = Image.new('RGB', (T[0].width * cols, T[0].height * -(-len(T) // cols)))
        for i, t in enumerate(T): S.paste(t, (i % cols * t.width, i // cols * t.height))
        S.save(ROOT + '/work/kns/title-%s.png' % name)
    sheet('sign', ['M_TITLE00'], (45, 65, 467, 320), 2); sheet('buttons', ['TITLE02C'], (0, 0, 256, 192), 3)
    for n in ('TITLE03C4', 'TITLE04C4', 'TITLE05C4', 'WARN_01', 'SR_MESSAGE'): sheet(n, [n], None, 1)
    sheet('menu', ['T_IROGAE'], (0, 0, 440, 392), 2); sheet('quit', ['TITLE05_%d' % i for i in range(1, 9)], (0, 0, 370, 140), 1, 2); sheet('stamps', ['STAMP/STAMP%d' % i for i in range(28, 36)], None, 3, 2); sheet('stamps-s', ['STAMP/STAMP%dS' % i for i in range(28, 36)], (0, 0, 150, 120), 3, 2)
    S = [n for n in P if n.startswith('SAM_')]
    for i in range(0, len(S), 2): sheet('sam%d' % (i // 2), S[i:i + 2], None, 1)
    C = ['LETTER/LETTER%dB' % i for i in CREDIT]; sheet('credits', C[:8], (30, 395, 200, 435), 3, 1); sheet('credits2', C[8:], (160, 400, 440, 440), 2, 1); sheet('credits-s', [c[:-1] + 'S' for c in C], (0, 0, 160, 120), 2, 2)
    assert not bad; print(len(new), 'pictures')
