"""256-colour pictures of Sakura 2 with lettering. patch(file, unpacked bytes) -> bytes; CLI: -> work/gfx/pal.png
A picture = file, palette file (big-endian 15 bit), size, how its pixels are stored; an op draws on it in RGB and the changed pixels go back to the nearest palette colour."""
import glob, os, re, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sw1_gfx as G
from sw1_gfx import BLACK, WHITE
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def raw(name): return open(sorted(glob.glob(ROOT + '/work/s2d?/SAKURA1/' + name))[0], 'rb').read()
def pal(name): v = np.resize(np.frombuffer(raw(name), '>u2'), 256).astype(int); return np.stack([v & 31, v >> 5 & 31, v >> 10 & 31], -1) * 255 // 31


def twid(n):
    y, x = np.mgrid[:n, :n]; m = np.zeros((n, n), int)
    for b in range(n.bit_length() - 1): m |= (y >> b & 1) << 2 * b | (x >> b & 1) << 2 * b + 1
    return m


def index(kind, w, h, o):
    """place in the file of each pixel"""
    if kind == 'rows': return o + np.arange(w * h).reshape(h, w)
    if kind == 'tiles': return o + np.arange(w * h).reshape(h // 32, w // 32, 32, 32).transpose(0, 2, 1, 3).reshape(h, w)
    return o + np.concatenate([twid(h) + k * h * h for k in range(w // h)], 1)          # twiddled squares


def put(im, r, t, z, fill=BLACK, al='l', font=G.R, **k): G.text(im, r, t, fill, None, 0, font, al, z, hard=False, **k)


def window(im):
    for x, c in ((18, 'A'), (110, 'B'), (202, 'C'), (294, 'D')): G.blank(im, (x, 19, x + 74, 49)); put(im, (x, 19, x + 74, 49), 'Port ' + c, 19, al='c')
    for y, t in ((21, 'OK'), (53, 'Cancel')): G.blank(im, (412, y, 464, y + 25), im.getpixel((411, y + 12))); put(im, (412, y, 464, y + 25), t, 19, WHITE, al='c')
    G.inpaint(im, (12, 247, 222, 277), lambda a: a.mean(-1) < 175, 2); put(im, (16, 247, 220, 277), 'Memory Card Select', 22, font=G.S)


def clear(im): G.inpaint(im, (200, 17, 466, 46), lambda a: a.mean(-1) < 170, 2); put(im, (200, 17, 462, 46), 'Sakura Wars Clear Records', 25, al='r', font=G.S)


def subtitle(im): G.blank(im, (0, 160, 640, 280), im.getpixel((5, 5))); put(im, (40, 170, 600, 260), '~ Thou Shalt Not Die ~', 54, (255, 100, 200), 'c', G.K)


CHORUS = 'Run, swift as light, Imperial Combat Revue!', 'Roar with thunder, Imperial Combat Revue!'
LYRICS = (('Even dreams scatter and fly; the capital freezes', 'Holding fast the light of love, warriors leap to the fray', 'To steel we pledge our very lives, maidens as one', 'Cutting down all evil, we show the world justice'),
          ('The city lights fade and die; the capital cowers', 'We paint it in rainbow hues; warriors leap to the fray', 'Passion in the dawn, maidens light the way', 'Until all evil falls, we show the world justice'),
          ('Darkness howls, torn asunder; the capital trembles', 'Our love song rings out; warriors leap to the fray', 'Hearts forged in steel, maidens clad in armor', 'Scattering evil before us, we show the world justice'))


def lyrics(L):
    """theme song under the opening film, six lines of 544 x 32: dark letters on the key colour (wording as in Sakura 1, sw1_gfx.KARA)"""
    def op(im):
        G.blank(im, (0, 0, 544, 192), (200, 200, 200, 255))
        for k, t in enumerate(L + CHORUS): put(im, (4, k * 32, 540, k * 32 + 32), t, 23, al='c', font=G.B)
        a = np.array(im); a[a[..., 0] > 135] = 255, 0, 255, 255; im.paste(Image.fromarray(a))
    return op


PICS = [*[('OB_D%d.CMP' % (k + 1), 'OB_D%d.PAL' % (k + 1), 544, 192, 0, 'rows', lyrics(L)) for k, L in enumerate(LYRICS)], ('PBOOK_FL71[123].CMP', 'PBOOK_FL71?.PAL', 496, 288, 0, 'rows', window), ('PBOOK_FL81.CMP', 'PBOOK_FL81.PAL', 496, 336, 0, 'rows', clear),
        ('KIMISINI.CMP', 'KIMISINI.CL', 640, 448, 1024, 'tiles', subtitle)]


def draw(d, p, w, h, o, kind, op):
    ix = index(kind, w, h, o); a = np.frombuffer(d, np.uint8); P = pal(p); q = a[ix]; old = P[q].astype(np.uint8); im = Image.fromarray(old).convert('RGBA'); op(im)
    new = np.array(im.convert('RGB')); ch = (new != old).any(-1); used = np.array([i for i in np.unique(q) if tuple(P[i]) != (0, 255, 0)])
    v = new[ch].astype(int); q = q.copy(); q[ch] = used[((v[:, None] - P[used][None]) ** 2).sum(-1).argmin(1)]; out = bytearray(d); np.frombuffer(out, np.uint8)[ix] = q; return bytes(out), old, P[q].astype(np.uint8)


DOOR = 'Press the Open button to open the\ndisc door, %s,\nthen close the disc door.'
CAUTION = {0: "The memory card is not ready to use.\nPlease go to the console's File menu\nand delete everything on the card\n(initialize it).",
           2: 'The game record could not be loaded\ncorrectly.\nThe game cannot be resumed\nfrom this record.',
           3: "Save data cannot be created, so you\nwon't be able to play to the end.\nPlease use a memory card with\n      or more free blocks.",
           4: 'No save data has been created, so the\ngame cannot go on. Please use\n      or more free blocks\non a memory card, then start again.',
           5: 'Please change discs.\n' + DOOR % 'swap Disc 1 for Disc 2', 6: 'Please change discs.\n' + DOOR % 'swap Disc 2 for Disc 3',
           13: 'This is Disc 1.\nThe game cannot go on from it.\nTo continue, please change to Disc 3.', 14: 'The game record could not be saved\ncorrectly.',
           15: 'The game record could not be loaded\ncorrectly.'}
CAUTION[1] = CAUTION[0]
for _n in (1, 2, 3):
    CAUTION[6 + _n] = 'Please change discs.\n' + DOOR % ('insert Disc %d' % _n); CAUTION[9 + _n] = 'This is not Disc %d of Sakura Wars 2.\n' % _n + DOOR % ('insert Disc %d' % _n)
    CAUTION[15 + _n] = 'There is no disc in the console.\n' + DOOR % ('insert Disc %d' % _n)


def caution(cg, mp):
    """(tiles, map) of the 19 warning screens, 20 x 14 tiles each; %d blocks: the game writes the number at the start of its line"""
    M = np.frombuffer(mp, '>u4').astype(int) // 2; T = np.frombuffer(cg, np.uint8).reshape(-1, 32, 32); P = pal('CAUTIO01.CL'); tiles, at, out = [bytes(1024)], {bytes(1024): 0}, []
    for k in range(19):
        q = T[M[k * 280:k * 280 + 280]].reshape(14, 20, 32, 32).transpose(0, 2, 1, 3).reshape(448, 640).copy(); box = np.s_[204:357, 56:588]; bg = q[330, 580]
        r = q[box]; v, n = np.unique(r[r != bg], return_counts=True); u = np.unique(r, return_counts=True); bg = u[0][u[1].argmax()]
        far = np.abs(P[v] - P[bg]).sum(1); ink = v[np.where(far > far.max() * .6, n, 0).argmax()]
        m = Image.new('L', (532, 153)); f = G.ImageFont.truetype(G.R, 27 * 4); big = Image.new('L', (532 * 4, 612)); L = CAUTION[k].split('\n')
        for i, l in enumerate(L):
            z = f if f.getlength(l) <= 505 * 4 else G.ImageFont.truetype(G.C, 28 * 4); assert z.getlength(l) <= 520 * 4, l
            x = 78 if l[0] == ' ' else 22; G.ImageDraw.Draw(big).text((x * 4, (25 + i * 27) * 4 if k not in range(5) else round(24.5 + i * 27) * 4), l.strip(), 255, font=z, anchor='ls')
        m = np.array(big.resize((532, 153), Image.LANCZOS)) / 255; ramp = P[bg] * (1 - m[..., None]) + P[ink] * m[..., None]; used = np.append(v, [bg]); used = used[used != 0]
        q[box] = used[((ramp[:, :, None] - P[used][None, None]) ** 2).sum(-1).argmin(-1)]; q[box][m < .06] = bg
        for t in q.reshape(14, 32, 20, 32).transpose(0, 2, 1, 3).reshape(-1, 32, 32):
            t = t.tobytes()
            if t not in at: at[t] = len(tiles); tiles.append(t)
            out.append(at[t] * 2)
    assert len(tiles) <= len(T), 'more tiles than before'; return b''.join(tiles).ljust(len(cg), b'\0'), np.array(out, '>u4').tobytes()


def patch(f, d):
    b = os.path.basename(f)
    if b == 'CAUTION.CMP': return caution(d, raw('CAUTION.A'))[0]
    if b == 'CAUTION.A': return caution(__import__('s8c').unpack(raw('CAUTION.CMP')), d)[1]
    for n, *spec in PICS:
        if re.fullmatch(n, b): d = draw(d, *spec)[0]
    return d


def wanted(f): return os.path.basename(f) in ('CAUTION.CMP', 'CAUTION.A') or any(re.fullmatch(n, os.path.basename(f)) for n, *_ in PICS)


if __name__ == '__main__':
    import s8c; im = Image.new('RGB', (1290, 3000), (90, 0, 90)); y = 0
    for n, *spec in PICS:
        _, a, b = draw(s8c.unpack(raw(n)), *spec); im.paste(Image.fromarray(a), (0, y)); im.paste(Image.fromarray(b), (645, y)); y += len(a) + 4
    im.crop((0, 0, 1290, y)).save('work/gfx/pal.png')
    cg, mp = caution(s8c.unpack(raw('CAUTION.CMP')), raw('CAUTION.A')); P = pal('CAUTIO01.CL').astype(np.uint8); M = np.frombuffer(mp, '>u4').astype(int) // 2; T = np.frombuffer(cg, np.uint8).reshape(-1, 32, 32); im = Image.new('RGB', (1932, 7 * 452))
    for k in range(19): im.paste(Image.fromarray(P[T[M[k * 280:k * 280 + 280]].reshape(14, 20, 32, 32).transpose(0, 2, 1, 3).reshape(448, 640)]), (k % 3 * 644, k // 3 * 452))
    im.save('work/gfx/caution.png')
