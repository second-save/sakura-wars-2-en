"""Add ASCII glyphs (index = character code) to a Sakura 1 FONT file. Cells: 32x32, 4bpp twiddled, value 0 = ink ... 15 = clear.
The game measures each glyph's ink at load: advance = ink width + 2. Usage: sw1_font.py IN.FNT OUT.FNT [preview.png]"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TTF, SIZE, SQUEEZE, BASE = os.path.join(ROOT, 'fonts/MPLUSRounded1c-Medium.ttf'), 27, 0.86, 25
CHARS = [chr(c) for c in range(0x20, 0x7f)]
SPACE = 8       # advance of a blank, px


def part(v):
    r = 0
    for b in range(5):
        r |= (v >> b & 1) << 2 * b
    return r


TW = np.array([[part(y) | part(x) << 1 for x in range(32)] for y in range(32)])


def encode(a):
    """a: 32x32 array of 0..15 cell values -> 512 bytes"""
    flat = np.zeros(1024, np.uint8)
    flat[TW.reshape(-1)] = a.reshape(-1)
    return (flat[0::2] | flat[1::2] << 4).tobytes()


def decode(b):
    b = np.frombuffer(b, np.uint8)
    return np.stack([b & 15, b >> 4], -1).reshape(-1)[TW]


def glyph(ch):
    a = np.full((32, 32), 15, np.uint8)
    if ch == ' ':
        # shortcut: advance comes from ink, so a blank is two 7%-opacity dots SPACE-2 px apart (not visible on the text boxes)
        a[31, 0] = a[31, SPACE - 3] = 14
        return a
    S = 4
    f = ImageFont.truetype(TTF, SIZE * S, layout_engine=ImageFont.Layout.BASIC)
    im = Image.new('L', (64 * S, 32 * S))
    ImageDraw.Draw(im).text((8 * S, BASE * S), ch, 255, f, anchor='ls')
    im = im.resize((int(64 * SQUEEZE), 32), Image.LANCZOS)
    v = 15 - (np.asarray(im, np.uint16) + 8) // 17
    cols = np.where((v < 13).any(0))[0]
    v = v[:, cols[0]:cols[-1] + 1]
    assert v.shape[1] <= 32, ch
    a[:, :v.shape[1]] = v
    return a


def patch(d, keep=''):
    """Draw the full-width ASCII codes with the same narrow glyphs too, but not those in `keep` (staff roll: its parser reads plain ASCII as layout codes)"""
    n = struct.unpack_from('>I', d, 16)[0]
    idx = 24
    img = d.find(b'FIMG', idx + 4 * n)
    size, cells = struct.unpack_from('>II', d, img + 4)
    out = bytearray(d[:img + 16 + cells * 512])
    for k, ch in enumerate(CHARS):
        assert struct.unpack_from('>H', d, idx + 4 * ord(ch))[0] == 0xffff
        struct.pack_into('>HBB', out, idx + 4 * ord(ch), cells + k, 0, 32)
        out += encode(glyph(ch))
        if ch != ' ' and ch not in keep:
            c = struct.unpack('>H', full(ch))[0] & 0x3fff
            struct.pack_into('>HBB', out, idx + 4 * c, cells + k, 0, 32)
    struct.pack_into('>II', out, img + 4, size + 512 * len(CHARS), cells + len(CHARS))
    return bytes(out + d[img + 8 + size:])


def full(ch):
    """cp932 bytes of the full-width form of an ASCII character"""
    return {'"': '\u201d', "'": '\u2019', '-': '\uff0d', '~': '\uff5e', '\\': '\uff3c'}.get(ch, chr(ord(ch) + 0xfee0)).encode('cp932')


def widths():
    """Advance per ASCII character, the way the game computes it."""
    w = {}
    for ch in CHARS:
        c = np.where((glyph(ch) < 15).any(0))[0]
        w[ch] = int(c[-1] - c[0] + 3)
    return w


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    i = d.find(b'FIMG') + 16
    assert encode(decode(d[i + 5120:i + 5632])) == d[i + 5120:i + 5632]
    o = patch(d)
    open(sys.argv[2], 'wb').write(o)
    W = widths()
    t = 'The quick brown fox jumps over the lazy dog, and then Sakura says "Oh, Ensign Ogami! You really came!"'
    print(len(d), len(o), 'avg %.1f px' % (sum(W[c] for c in t) / len(t)), W)
    if len(sys.argv) > 3:
        im = np.full((40, 1400), 15, np.uint8); x = 0
        for c in t:
            g = glyph(c); im[4:36, x:x + 32] = np.minimum(im[4:36, x:x + 32], g); x += W[c]
        Image.fromarray((im * 17).astype(np.uint8)).crop((0, 0, x + 4, 40)).save(sys.argv[3])
