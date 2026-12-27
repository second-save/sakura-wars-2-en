"""Picture tables in the Sakura 2 programs (work/s2d1). Two record formats: L = u16 w/16, u16 h/16, u32 off/32; S = u32 off/32, u32 VDP1 size word.
sw2_tab.py                         list of every table: program, place, format, number of pictures, end of data
sw2_tab.py PROG PLACE FILE [--base HEX] [--depth 4|8] [--rot] [--pal FILE.PAL:BANK]   sheet work/tab/FILE_PLACE.png, numbered like the table"""
import argparse, glob, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sw2_idx
ROOT = 'work/s2d1/'


def rec(d, i, fmt):
    if fmt == 'L':
        w, h, o = struct.unpack_from('<HHI', d, i); return w * 16, h * 16, (o & 0xffff) * 32
    o, s = struct.unpack_from('<2I', d, i); return (s & 0x3f00) >> 4, (s & 255) << 1, (o & 0xffff) * 32


def table(d, i, fmt):
    """[(w, h, offset)] from place i for as long as each picture starts where the one before ends (4 or 8 bits per pixel)"""
    out = [rec(d, i, fmt)]
    while i + 16 <= len(d):
        i += 8; w, h, o = out[-1]; n = rec(d, i, fmt); g = n[2] - o
        if not w * h or g not in ((w * h // 2 + 31) // 32 * 32, (w * h + 31) // 32 * 32):
            break
        out.append(n)
    return out[:-1] if not out[-1][0] * out[-1][1] else out


def tables(d, least=5):
    for fmt in 'LS':
        i = 0
        while i + 16 <= len(d):
            t = table(d, i, fmt)
            if len(t) >= least and len({x[:2] for x in t}) > 1: yield i, fmt, t; i += 8 * len(t)
            else: i += 2 if fmt == 'L' else 4


def load(name):
    name, _, o = name.partition('@'); d = open(sorted(glob.glob('work/s2d?/**/' + name, recursive=True))[0], 'rb').read(); o = int(o or '0', 16); return sw2_idx.member(d, o) or d[o:]


def pixels(d, w, h, o, depth):
    b = np.frombuffer(d[o:o + w * h * depth // 8].ljust(w * h * depth // 8, b'\0'), np.uint8)
    return (np.stack([b >> 4, b & 15], -1) if depth == 4 else b).reshape(h, w)


def depth_of(t, k):
    w, h, o = t[k]; return 8 if k + 1 < len(t) and t[k + 1][2] - o >= w * h else 4


if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('what', nargs='*'); A.add_argument('--base', default='0'); A.add_argument('--depth', type=int)
    A.add_argument('--rot', action='store_true'); A.add_argument('--n', type=int); A.add_argument('--fmt'); a = A.parse_args()
    if not a.what:
        for f in sorted(glob.glob(ROOT + '**/*.BIN', recursive=True)):
            d = open(f, 'rb').read()
            if len(d) < 900000:
                for i, fmt, t in tables(d): print(os.path.basename(f), hex(i), fmt, len(t), 'to', hex(t[-1][2]), 'first', '%dx%d' % t[0][:2])
        sys.exit()
    d = load(a.what[0]); p = int(a.what[1], 16); u = load(a.what[2]); base = int(a.base, 16)
    t = max((table(d, p, f) for f in (a.fmt or 'LS')), key=len)
    L, x, y, row, W = [], 0, 0, 0, 1500
    for k, (w, h, o) in enumerate(t):
        dp = a.depth or depth_of(t, k); im = pixels(u, w, h, base + o, dp)
        if a.rot: im = np.rot90(im)
        im = Image.fromarray((im * (17 if dp == 4 else 1)).astype(np.uint8))
        if x + max(im.width, 60) > W: x, y, row = 0, y + row + 14, 0
        L.append((k, im, x, y, w, h)); x += max(im.width, 60) + 4; row = max(row, im.height)
    S = Image.new('RGB', (W, y + row + 14), (80, 0, 80)); D = ImageDraw.Draw(S)
    for k, im, x, y, w, h in L: S.paste(im, (x, y + 12)); D.text((x, y), '%d %dx%d' % (k, w, h), fill=(255, 255, 0))
    os.makedirs('work/tab', exist_ok=True); n = 'work/tab/%s_%s.png' % (a.what[2].split('.')[0], a.what[1]); S.save(n); print(n, S.size, len(t))
