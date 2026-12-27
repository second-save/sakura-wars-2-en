"""Fonts of Sakura 3: SKFONT.CG 26x26, SKFONT2 24x24, SKFONT3 / 4 22x22; 3488 cells; one byte = two pixels one above the other (low nibble = upper).
English letters are drawn at the left of the full-width cells of the same letters; widths() = their advance at 26 (used by sw3_exe). Accents use the cells of ACC. CLI: sw3_font.py OUT.png [TEXT]"""
import functools, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZES = {'SKFONT.CG': 26, 'SKFONT2.CG': 24, 'SKFONT3.CG': 22, 'SKFONT4.CG': 22}


def load(b, n): v = np.frombuffer(b, np.uint8).reshape(-1, n // 2, n); return np.stack([v & 15, v >> 4], 2).reshape(-1, n, n)
def save(a): n = a.shape[1]; v = a.reshape(-1, n // 2, 2, n); return (v[:, :, 0] | v[:, :, 1] << 4).astype(np.uint8).tobytes()


ACC = 'éèêëàâçôîïûùÉÀÇÎ'                # cells of the Russian capitals 8440.. (never used in the scripts)
TTF = ROOT + '/fonts/MPLUSRounded1c-Medium.ttf'
SIGNS = {"'": 0x8166, '"': 0x8168, '-': 0x817c, '~': 0x8160, '`': 0x8165, '\\': 0x815f, '♪': 0x81f4}


def code(ch):
    if ch in ACC: return 0x8440 + ACC.index(ch)
    if ch in SIGNS: return SIGNS[ch]
    b = ('\u3000' if ch == ' ' else chr(ord(ch) + 0xfee0)).encode('cp932'); return b[0] << 8 | b[1]


def cell(c):
    """number of the cell of a code (the sheet has the codes in order, without the gaps)"""
    hi, lo = c >> 8, c & 255
    if hi == 0x84: return 426 + lo - 0x40
    if hi == 0x82: return lo - 0x4f + 147 if lo < 0x60 else lo - 0x60 + 157 if lo < 0x80 else lo - 0x81 + 183
    if lo < 0xad: return lo - 0x40 - (lo > 0x7f)
    return {0xf4: 141}[lo]


CHARS = [chr(i) for i in range(33, 127)] + list(ACC)


@functools.lru_cache(None)
def fnt(n): return ImageFont.truetype(TTF, n * 23 / 26)


@functools.lru_cache(None)
def glyph(ch, n):
    """(cell, advance) at size n"""
    im = Image.new('L', (n * 4, n * 4)); D = ImageDraw.Draw(im); D.text((n, round(n * 0.79) + n), ch, font=fnt(n), fill=255, anchor='ls'); a = np.asarray(im); x = np.flatnonzero(a.max(0))
    x0, x1 = x[0], x[-1] + 1; g = a[n:2 * n, x0:min(x1, x0 + n - 1)]; out = np.zeros((n, n), np.uint8); out[:, 1:1 + g.shape[1]] = (g.astype(int) * 15 + 127) // 255
    return out, min(n, x1 - x0 + max(2, round(n / 13)))


def widths():
    w = {code(c): glyph(c, 26)[1] for c in CHARS}; w[code(' ')] = 7
    for c in '0123456789': w[code(c)] = max(w[code(d)] for d in '0123456789')
    return w


def paint(b, n):
    """font file with the English letters"""
    a = load(b, n)
    for c in CHARS: a[cell(code(c))] = glyph(c, n)[0]
    a = np.where(np.arange(len(a))[:, None, None] == cell(code('♪')), load(b, n), a); return save(a)


W = None


def width(s):
    global W
    W = W or widths(); return sum(W[code(c)] if c != '♪' else 28 for c in s)


def sjis(s):
    """English line -> bytes for a script"""
    return b''.join(p.encode() if k % 2 else b''.join(code(c).to_bytes(2, 'big') for c in p) for k, p in enumerate(re.split(r'(@c\d+|%xt\d|%[st]\d+)', s)))


if __name__ == '__main__':
    T = sys.argv[2:] or ["Monsieur Ogami! Grand Mère is waiting", 'for you at the Chat Noir. "Quickly, now!"', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789', 'abcdefghijklmnopqrstuvwxyz éèêëàâçôîïûùÉÀÇÎ', "!?.,:;()-/&%'~*+=[]$#@"]
    H = [load(paint(open(ROOT + '/work/s3d1/' + f, 'rb').read(), n), n) for f, n in SIZES.items()]; im = Image.new('L', (720, 28 * len(T) * 3)); y = 0
    for a in H[:3]:
        n = a.shape[1]
        for t in T:
            x = 0
            for c in t: im.paste(Image.fromarray(np.maximum(np.asarray(im.crop((x, y, x + n, y + n))), a[cell(code(c))] * 17)), (x, y)); x += round((W or widths())[code(c)] * n / 26)
            y += 28
    print([width(t) for t in T]); im.save(sys.argv[1])
