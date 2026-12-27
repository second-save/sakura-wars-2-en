"""Sakura Taisen: Oogami Ichirou Funtouki. Messages of a chapter (Mxx.MTB): "mtb\\x1a", count at +10, offsets from +16.
Readable form: | new line, {c1} colour, {speaker face} at the start; pauses and typing speeds are dropped (rebuilt by `encode`)."""
import json, os, re, struct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAPTERS = 'M00 M01 M02 M03 M04 M05 M06 M07 MMR MP3'.split()
WHO = dict(zip(range(0x81, 0x90), 'Ogami Sakura Sumire Maria Kanna Iris Kohran Orihime Leni Kaede Kohran2 X8c X8d X8e X8f'.split()))
SIZE = {0xf6: 2, 0xf7: 3, 0xf8: 2, 0xf9: 3, 0xfa: 2, 0xfb: 3}


def split(b): n, = struct.unpack_from('<H', b, 10); at = struct.unpack_from('<%dI' % n, b, 16) + (len(b),); return [b[x:y] for x, y in zip(at, at[1:])]


def codes(m):
    """message -> its commands and letters, as slices"""
    i = 0
    while i < len(m):
        n = 2 if m[i] < 0x90 else SIZE.get(m[i], 1); yield m[i:i + n]; i += n
        if m[i - n] == 0xff: return


def read(m, glyphs):
    o = ''
    for c in codes(m):
        h = c[0]
        if h < 0x80: k = (h & 15) << 8 | c[1]; o += glyphs[k] if k < len(glyphs) else '{%x}' % k
        elif h < 0x90: o += '{%s %02x}' % (WHO.get(h, '-'), c[1])
        elif h < 0xd0: o += '{c%d}' % (h & 15)
        elif h in (0xe0, 0xf0): o += '　'
        elif h == 0xfe: o += '|'
        elif h in (0xf6, 0xf7, 0xf2): o += '{%s}' % c.hex()
        elif h == 0xf4: o += '{w}'
    return re.sub(r'\|?\{w\}\|?$', '', o)
