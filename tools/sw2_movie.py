"""English for the Sakura 2 movies (SAKURA0/SK2MV_nn.SFD): subtitles from text/sw2/movies.tsv, "Next Time" and the title cards of the previews (43-54), the date caption of 03.
sw2_movie.py NN SRC DST | sw2_movie.py NN SRC --preview OUT.png SEC..   (drawing helpers and film patching: sw1_movie.py, sfd.py)
A title card is the still picture of the same episode (sw2_screens.py): the change between its Japanese and English versions is added as strongly as the card shows."""
import functools, glob, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c, sfd, sw1_movie as M, sw2_bg as B, sw2_screens as S
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS = dict(zip(range(43, 55), S.TITLES.items()))


def subs(num):
    L = [l.rstrip('\n').split('\t') for l in open(ROOT + '/text/sw2/movies.tsv', encoding='utf-8') if l[0] != '#']
    return [(float(a), float(b), t) for n, a, b, t in L if int(n) == num]


def layer(lines, size, y, step, stroke, w, h):
    """like sw1_movie.layer; 384x288 films are shown 576 wide, the 288x144 previews are square"""
    keep, M.wide = M.wide, lambda w, h: 576 if w == 384 else w
    try: return M.layer(lines, size, y, step, stroke, w, h)
    finally: M.wide = keep


@functools.lru_cache(None)
def stills(num):
    (f, o), spec = CARDS[num]; d = open(glob.glob('%s/work/s2d?/SAKURA1/%s.ALL' % (ROOT, f))[0], 'rb').read()
    a = B.rgb1555(B.screen(B.tiles(s8c.unpack(d[o:]))[1:])[:480]); return a, S.title(a, *spec)


def hp(a, r=5): return a - M.blur(a, r)
def share(f, d): return float((f * d).sum() / (d * d).sum())


class Edit:
    def __init__(s, num, src):
        s.num = num; s.w, s.h, s.fps = sfd.info(open(src, 'rb').read()); z = 23 if s.w == 384 else 13
        F = ImageFont.truetype(M.F + 'MPLUSRounded1c-Medium.ttf', z * 4); s.head = s.card = s.date = None
        s.subs = [(round(a * s.fps), round(b * s.fps), layer(t.split('|'), F, s.h - z // 2 - (z + 3) * t.count('|'), z + 3, 2 if z > 20 else 1.4, s.w, s.h)) for a, b, t in subs(num)]
        if num in CARDS: s.preview(src)
        if num == 3: s.caption(src)

    def preview(s, src):
        fr = [f.astype(np.float32) for n, f in enumerate(sfd.frames(src)) if n < 600]; s.head = fr[76]
        J, E = (Image.fromarray(i) for i in stills(s.num)); fit = lambda i, y, h=320: np.asarray(i.resize((s.w, s.h), Image.BOX, box=(0, y, 640, y + h)), np.float32)
        cor = lambda a, b: (a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1)
        best = max((cor(hp(fr[n]), hp(fit(J, y))), n, y) for n in range(490, 572, 6) for y in range(56, 90)); s.fit, s.n0, y = best
        jp = fr[s.n0]
        s.fit, y, h = max((cor(hp(jp), hp(fit(J, y, h))), y, h) for h in range(300, 341, 2) for y in range(50, 100)); j, e = fit(J, y, h), fit(E, y, h)
        m = Image.fromarray(((np.abs(e - j).max(-1) > 8) * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1)); m = np.asarray(m, np.float32)[..., None] / 255
        s.card = (jp, m * (e + M.blur(jp - j + 128, 8) - 128 - jp)); s.jp = hp(j) * (m > .5)
        big = ImageFont.truetype(M.SERIF, 178 * 4); s.en = np.zeros((4, s.h, s.w), np.float32)
        for k, c in enumerate(('NE', 'XT', 'TI', 'ME')):        # the four characters appear one after the other
            l, t, r, b = big.getbbox(c); g = Image.new('L', (r - l + 8, b - t + 8)); ImageDraw.Draw(g).text((4 - l, 4 - t), c, 255, font=big); x, y = k % 2 * s.w // 2, k // 2 * s.h // 2
            s.en[k, y + 4:y + s.h // 2 - 4, x + 5:x + s.w // 2 - 5] = np.asarray(g.resize((s.w // 2 - 10, s.h // 2 - 8), Image.LANCZOS)) / 255
        ink = s.head.max(-1) > 128; q = np.linspace(0, s.w, 5).astype(int); x = np.arange(s.w)[None]; J4 = [ink & (x >= q[k]) & (x < q[k + 1]) for k in range(4)]
        s.off = ~np.asarray(Image.fromarray((ink * 255).astype('uint8')).filter(ImageFilter.MaxFilter(9))).astype(bool); s.core = [np.asarray(Image.fromarray((j * 255).astype('uint8')).filter(ImageFilter.MinFilter(3))) > 0 for j in J4]
        red = fr[96]; bg = np.median(red[s.off], 0); s.red = (hp(red), red, s.heading(red)); assert np.median(red[s.core[0]], 0)[0] > 150 and bg.max() < 40, 'red heading not at frame 96'

    def heading(s, fr):
        bg = np.median(fr[s.off], 0); out = np.broadcast_to(bg, fr.shape).copy()
        if np.abs(fr[s.off] - bg).mean() > 6: return None
        for k in range(4): out = out * (1 - s.en[k][..., None]) + np.median(fr[s.core[k]], 0) * s.en[k][..., None]
        return out

    def caption(s, src):
        """03: the caption comes up over a still picture"""
        fr = [f.astype(np.float32) for n, f in enumerate(sfd.frames(src)) if n < 352]; full = np.mean(fr[300:330], 0); bg = np.mean(fr[258:262], 0); d = full - bg
        m = np.asarray(Image.fromarray(((d.min(-1) > 40) * 255).astype('uint8')).filter(ImageFilter.MaxFilter(7))) > 0; s.date = (d * m[..., None], m); s.bg = bg
        f = ImageFont.truetype(M.SERIF, 60 * 4); s.dl = layer(['Taisho 14', 'The Capital'], f, 118, 88, 0, s.w, s.h)

    def __call__(s, n, fr):
        new, f = None, fr.astype(np.float32)
        if s.head is not None and 46 <= n < 98: new = s.heading(f)
        if s.head is not None and new is None and 90 <= n < 130:                                  # dissolve into the first scene
            a = share(hp(f), s.red[0])
            if a > .04: new = f + min(a, 1) * (s.red[2] - s.red[1])
        if s.card and 440 < n < 640:
            col = np.abs(f - s.card[0]).mean((0, 2)) < 8; a = share(hp(f), s.jp) / share(hp(s.card[0]), s.jp)
            if n > s.n0 and col.any(): new = f + s.card[1] * np.asarray(Image.fromarray((col * 255).astype('uint8')[None]).filter(ImageFilter.MaxFilter(3)))[0][None, :, None] / 255
            elif n <= s.n0 and a > .06: new = f + s.card[1] * min(a, 1)
        if s.date and 255 < n < 352:
            a = share((f - M.blur(f, 12)) * s.date[1][..., None], s.date[0] - M.blur(s.date[0], 12)); a = min(max(a, 0), 1)
            if a > .05: m = np.asarray(Image.fromarray((s.date[1] * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255; new = f * (1 - m) + s.bg * m; new = new + (np.float32((244, 246, 255)) - new) * s.dl[0] * a
        for a, b, L in s.subs:
            if a <= n < b: new = M.draw(f if new is None else new, L, (250,) * 3, (10, 10, 10))
        return None if new is None else new.clip(0, 255).astype(np.uint8)


if __name__ == '__main__':
    num, src, dst = int(sys.argv[1]), sys.argv[2], sys.argv[3]; e = Edit(num, src)
    if dst != '--preview': sfd.patch(src, dst, e)
    else:
        want = {round(float(x) * e.fps) for x in sys.argv[5:]}; I = []
        for n, f in enumerate(sfd.frames(src)):
            if n in want: r = e(n, f); I.append(f if r is None else r)
        c = min(4 if e.w > 300 else 6, len(I)); sh = Image.new('RGB', (c * e.w, -(-len(I) // c) * e.h))
        for k, i in enumerate(I): sh.paste(Image.fromarray(i), (k % c * e.w, k // c * e.h))
        sh.save(sys.argv[4]); print(num, getattr(e, 'fit', ''), getattr(e, 'n0', ''))
