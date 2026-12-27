"""English for the Sakura 3 movies (.SFD): subtitles from text/sw3/movies.tsv and text/sw4/movies.tsv (names there: S4_NAME); heading, logo and title card of the previews H301-H311.
sw3_movie.py NAME SRC DST | sw3_movie.py NAME SRC --preview OUT.png SEC..   (film patching: sfd.py, lettering: sw3_art_titles.py)
All previews have the same timing (frames): 97-149 heading over the church, 444-517 logo built up and standing (H301: to the end), 518-527 dissolve, 528-596 title card, 597-610 doors.
The church without letters is frame 96, before the heading, seen from further away; the card's church is the same one, overexposed."""
import functools, os, sys
import numpy as np
from PIL import Image, ImageChops, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfd, sw1_movie as M, sw3_art_titles as A
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = {'H3%02d' % i: 'Next Time' if i > 1 else 'Preview' for i in range(1, 12)}
Y, X = np.mgrid[0:480, 0:640].astype(np.float32); f32 = lambda i: np.asarray(i, np.float32)
FAR = .617, 277                                                                                     # size and centre line of frame 96 in the standing church
CAMERA = dict(zip(range(97, 105), (.93, .8685, .816, .7675, .7245, .686, .65, .619)))               # the same while the camera moves back, centre line 277
ZOOM = dict(zip(range(97, 112), (2.6, 2.5, 2.4, 2.3, 2.25, 2.2, 2.15, 2.1, 2.05, 2, 1.75, 1.5, 1.3, 1.13, 1.04)))        # heading: size, visibility, whiteness
SEEN = dict(zip(range(97, 106), (.05, .12, .22, .34, .46, .58, .7, .82, .93)))
WHITE = {107: .25, 108: .5, 109: .75, 110: .95, 111: 1, 112: 1, 113: .95, 114: .65, 115: .38, 116: .15}
FLASH = {483: 1.1, 484: 1.27, 485: 1.48, 486: 1.27, 487: 1.1}
MIX = dict(zip(range(518, 528), (.095, .195, .287, .39, .495, .59, .69, .79, .885, .965)))
DOORS = dict(zip(range(597, 614), ((5, 315), (21, 297), (37, 281), (52, 267), (66, 253), (78, 241), (90, 229), (101, 218), (110, 208), (119, 200), (127, 192), (134, 184), (140, 178), (145, 173), (150, 168), (153, 165), (156, 163))))
LOGO = 1, -1, .9965, 26.8          # place of the title screen's logo in the film


def subs(name):
    L = [l.rstrip('\n').split('\t') for g in ('sw3', 'sw4') if os.path.exists(p := '%s/text/%s/movies.tsv' % (ROOT, g)) for l in open(p, encoding='utf-8') if l.strip() and l[0] != '#']
    return [(float(a), float(b), t) for n, a, b, t in L if n == name]


def layer(lines, size, y, step, stroke, w, h):
    """like sw1_movie.layer; every film is shown 640x480"""
    keep, M.wide = M.wide, lambda w, h: h * 4 // 3
    try: return M.layer(lines, size, y, step, stroke, w, h)
    finally: M.wide = keep


def big(a): return a if a.shape[:2] == (480, 640) else f32(Image.fromarray(a.astype('uint8')).resize((640, 480), Image.BICUBIC))
def soft(m, r): return f32(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)))[..., None] / 255
def over(a, rgba): k = f32(rgba); return a + (k[..., :3] - a) * k[..., 3:] / 255
def box(x0, y0, x1, y1, r=2): return soft((X >= x0) & (X < x1) & (Y >= y0) & (Y < y1), r)


def zoom(a, s, cy, cx=320):
    """picture (0..255) s times larger around a point"""
    return np.stack([f32(Image.fromarray(a[..., c]).transform((640, 480), Image.AFFINE, (1 / s, 0, cx - cx / s, 0, 1 / s, cy - cy / s), Image.BILINEAR)) for c in range(a.shape[-1])], -1)


def rays(a, s, b, cy, cx=320, k=24):
    """blurred outwards from a point, weaker and weaker"""
    w = 1.3 - np.arange(k) / k; return sum(zoom(a, s * (1 + b * i / k), cy, cx) * v for i, v in enumerate(w / w.sum()))


class Edit:
    def __init__(s, name, src):
        s.name = name; s.w, s.h, s.fps = sfd.info(open(src, 'rb').read()); z = s.h * 26 / 480; F = ImageFont.truetype(A.R, round(z * 4))
        s.subs = [(round(a * s.fps), round(b * s.fps), layer(t.split('|'), F, s.h * 456 / 480 - z * 1.12 * t.count('|'), z * 1.12, s.h * 2.2 / 480, s.w, s.h)) for a, b, t in subs(name)]
        s.film = name == 'H301'; s.head = None
        if name in HEAD: s.preview(src)

    def small(s, a): return a if (s.w, s.h) == (640, 480) else np.stack([f32(Image.fromarray(a[..., c].astype(np.float32)).resize((s.w, s.h), Image.LANCZOS)) for c in range(a.shape[-1])], -1)

    def preview(s, src):
        fr = {n: f.astype(np.float32) for n, f in zip(range(591), sfd.frames(src)) if n in (96, 130, 436, 456, 481, 482, 517, 570)}
        s.near, d = big(fr[96]), big(fr[130]); c = np.clip((Y[..., None] - 143) / 185, 0, 1); m = box(128, 146, 512, 326, 3)
        st = np.where((c > 0) & (c < 1), d[143:144] * (1 - c) + d[328:329] * c, d); s.church = st * (1 - m) + zoom(s.near, *FAR) * m; s.heading(d)
        s.bg = fr[436]; L = f32(A.mapped(A.logo()[0], LOGO, A.FULL)); rib = box(153, 314, 482, 353, 0)
        s.rib = s.small(rib); s.text = s.small(L[..., 3:] * rib / 255); k = L[..., 3:] * (1 - rib); L = s.small(np.concatenate([L[..., :3] * k / 255, k], -1)); s.logo = L[..., :3], L[..., 3:] / 255
        s.old = s.small(soft(f32(functools.reduce(ImageChops.lighter, [A.area(p, LOGO) for p in (A.OLD, A.WING, A.BLOB)]).filter(ImageFilter.MaxFilter(5))) / 255, .7)); s.wing = s.small(f32(A.area(A.WING, LOGO).filter(ImageFilter.MaxFilter(7)))[..., None] / 255); s.x, s.y = s.small(X[..., None]), s.small(Y[..., None])
        s.halo = np.maximum(s.old, s.small(box(14, 150, 110, 300))); s.trail = s.small(box(225, 150, 396, 196, 1)), s.small(box(425, 232, 475, 300, 1)); s.foot = s.small(box(50, 296, 102, 328, 1)); s.band = s.small(box(110, 300, 500, 366, 1)); s.start, s.three, s.stand, s.jp = (fr[n] for n in (456, 481, 517, 570)); s.lit = big(s.logoed(482, fr[482])); s.last = s.logoed(517, fr[517])
        s.card = s.logoed(570, s.jp) if s.film else s.title(big(s.jp)); s.new = (np.abs(s.card - s.jp).max(-1, keepdims=True) > 0) * 1.

    def heading(s, d):
        """letters, French line and glow as one premultiplied layer that gives the standing picture when put on the church"""
        m, base = A.shape(HEAD[s.name], A.S, 92, 0, .86); m = A.put(m, 320 - m.width / A.Z / 2, 246 - base / A.Z); a = f32(A.down(m))[..., None] / 255
        t = f32(A.down(A.grow(m, 4)))[..., None]; glow = np.maximum(rays(f32(A.down(A.grow(m, 12)))[..., None], .95, .3, 215, k=48), soft(t[..., 0] / 255, 9) * 255) / 255; ink = np.stack([np.interp(Y, (174, 200, 216, 230, 246), v) for v in ((50, 105, 215, 240, 250), (0, 0, 22, 130, 205), (0, 10, 48, 145, 212))], -1)
        col = np.float32((178, 214, 152)); P, k = col * glow * .9, glow * .9
        for v, c in (soft(t[..., 0] / 255, 1.5), 255), (a, ink): P, k = P * (1 - v) + c * v, k * (1 - v) + v
        v = np.abs(d - s.church).max(-1) / 255; q = np.maximum(soft(f32(Image.fromarray((v.clip(0, 1) * 255).astype('uint8')).filter(ImageFilter.MaxFilter(9))) / 255, 2)[..., 0], v)[..., None]
        low = np.clip((Y[..., None] - 256) / 8, 0, 1) * (Y[..., None] < 330); q = q * low; F = low * d - (low - q) * s.church
        s.head = np.concatenate([P * (1 - q) + F, (k * (1 - q) + q) * 255], -1).astype(np.float32); s.still = s.on(s.church, s.head)

    def on(s, a, H): return a * (1 - H[..., 3:] / 255) + H[..., :3]

    def entry(s, n):
        """the heading flies in: camera moving back, letters getting smaller, then white for a moment"""
        a = s.church
        if n in CAMERA: c = CAMERA[n]; m = zoom(box(10, 8, 630, 472, 5) * 255, c, 277) / 255; a = zoom(a, c / FAR[0], 277) * (1 - m) + zoom(s.near, c, 277) * m
        H = rays(s.head, ZOOM[n], .3 if n < 107 else (112 - n) * .05, 215) if n in ZOOM else s.head.copy()
        H[..., :3] += (H[..., 3:] - H[..., :3]) * WHITE.get(n, 0); return s.on(a, H * SEEN.get(n, 1))

    def logoed(s, n, f):
        """frame with the English logo; its letters are uncovered from left to right while the original one is built up"""
        x = 40 + (n - 457) * 17; k = np.clip((x - s.x) / 14, 0, 1) if n < 488 else 1; hot = np.clip(1 - (x - s.x) / 90, 0, 1) if n < 488 else 0
        P, a = s.logo; w = s.wing * (s.y > {461: 290, 462: 268, 463: 205, 464: 168}.get(n, 999 if n < 461 else 0)); b = s.bg * (1 - w) + np.float32((255, 251, 246)) * w; b = b * (1 - a * k) + (P + (255 * a - P) * hot) * k
        if 470 < n < 480:       # afterimages of the Japanese letters above the English ones and where the 3 comes up
            u, v = s.trail; f = f * (1 - u) + s.stand * u; f = f * (1 - v) + (s.bg + (s.three - s.bg) * max(0, (n - 476) / 5)) * v
        if 456 < n < 483: u = s.foot; f = f * (1 - u) + s.start * u              # foot of the first Japanese letter, at the scroll
        if s.film and 504 < n < 536: u = s.band; f = f * (1 - u) + s.jp * u      # light that runs along with the Japanese subtitle
        m = s.halo if n < 488 else s.old; f = f * (1 - m) + b * m
        if n < 488: return f
        c0 = round(151 * s.w / 640); row = (s.jp if s.film else f)[:, c0 - 1:c0]; x = 150 + (n - 510) * 16 if s.film else 999
        t = s.text * np.clip((x - s.x) / 14, 0, 1); return f * (1 - s.rib) + (row + (255 - row) * t) * s.rib

    def title(s, J):
        """card: the church overexposed as in the film (fitted to what is visible of it) and the lettering of the still card"""
        hole = ((X >= 226) & (X < 414) & (Y >= 128) & (Y < 194)) | ((X >= 14) & (X < 626) & (Y >= 194) & (Y < 286)) | ((X >= 40) & (X < 600) & (Y >= 286) & (Y < 346)); st = s.church; P = np.empty_like(st)
        V = np.concatenate([st] + [M.blur(st, r) for r in (2, 5, 12, 30)] + [st[..., :1] * 0 + 1], -1)
        for c in range(3):
            p = J[..., c] * 0
            for _ in range(6): ok = ~hole & ~((J[..., c] >= 250) & (p >= 250) | (J[..., c] >= 250) & (p == 0)); p = V @ np.linalg.lstsq(V[ok][::3], J[..., c][ok][::3], rcond=None)[0]
            P[..., c] = p
        w = box(285, 84, 355, 304, 1); P = (P * (1 - w) + (M.blur(st, 2) * 1.5 + 40) * w).clip(0, 255); P += M.fill(np.where(hole[..., None], 0, J - P) + 128, hole) - 128
        c = A.CARDS[int(s.name[2:]) - 1] if s.name != 'H302' else A.CARDS[1][:3] + ((214, 34, 62), (240, 90, 110), A.WH, A.WH); m = np.maximum(box(228, 131, 412, 192), box(18, 195, 622, 285, 1)); L = A.lettering(c)
        a = s.small(np.maximum(m, soft(f32(L)[..., 3] > 0, 1))); return s.jp * (1 - a) + s.small(over(J * (1 - m) + P.clip(0, 255) * m, L)) * a

    def doors(s, n, f):
        """the card gets brighter while the doors close: brightness is read off the Japanese one, then given to the English one"""
        x0, x1 = DOORS[n]; o = f.copy(); q = slice(x0 + 2, x1 - 1); e = slice(x0, x1 + 1); k = np.ones(x1 + 1 - x0); k[[0, -1]] = .5; b = np.arange(0, 257, 8)
        for c in range(3):
            v, y = s.jp[:, q, c], f[:, q, c]; T = [(i + 4, np.median(y[g])) for i in b[:-1] for g in [(v >= i) & (v < i + 8)] if g.sum() > 20]
            if T: o[:, e, c] += k * (np.interp(s.card[:, e, c], [t[0] for t in T], np.maximum.accumulate([t[1] for t in T])) - f[:, e, c])
        return f + (o - f) * s.new

    def lettered(s, n, f):
        if 97 <= n < 117: return s.small(s.entry(n))
        if 117 <= n < 150: m = box(60, 120, 580, 340, 6); m = s.small(m); return f * (1 - m) + s.small(s.still) * m
        if 444 <= n < 483: return s.logoed(n, f)
        if n in FLASH: return s.small((rays(s.lit, 1, .16, 215, 470) * FLASH[n]).clip(0, 255))
        if 488 <= n < (597 if s.film else 518): return s.logoed(n, f)
        if n in MIX and not s.film: return s.last * (1 - MIX[n]) + s.card * MIX[n]
        if 528 <= n < 597: return f + (s.card - f) * s.new
        if n in DOORS: return s.doors(n, f)

    def __call__(s, n, fr):
        f = fr.astype(np.float32); new = s.lettered(n, f) if s.head is not None else None
        for a, b, L in s.subs:
            if a <= n < b: new = M.draw(f if new is None else new, L, (250,) * 3, (10, 10, 10))
        return None if new is None else new.clip(0, 255).round().astype(np.uint8)


if __name__ == '__main__':
    name, src, dst = sys.argv[1:4]; e = Edit(name, src)
    if dst != '--preview': sfd.patch(src, dst, e)
    else:
        want = {round(float(x) * e.fps) for x in sys.argv[5:]}; I = []
        for n, f in enumerate(sfd.frames(src)):
            if n in want: r = e(n, f); I.append(Image.fromarray(f if r is None else r).resize((640, 480), Image.BICUBIC))
        c = min(4, len(I)); sh = Image.new('RGB', (c * 640, -(-len(I) // c) * 480))
        for k, i in enumerate(I): sh.paste(i, (k % c * 640, k // c * 480))
        sh.save(sys.argv[4])
