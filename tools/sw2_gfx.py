"""English lettering in the pictures of Sakura 2, from text/sw2/pictures.tsv. pictures() -> [(original bytes, English bytes)]; patch(data) swaps every copy found.
CLI: sw2_gfx.py [FILE..]  -> work/gfx/FILE_PLACE.png, original and English side by side"""
import collections, functools, os, sys, warnings
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sw1_gfx as G, sw2_tab as T
SRC = 'text/sw2/pictures.tsv'


def groups():
    out = []
    for l in open(SRC, encoding='utf-8'):
        l = l.rstrip('\n')
        if l.startswith('@'):
            f, prog, place, *o = l[1:].split(); out.append(((f, prog, place, o), {}))
        elif l and l[0] != '#':
            k, t = l.split('\t'); out[-1][1][int(k)] = t.replace('\\n', '\n')
    return out


def layout(prog, place):
    """[(w, h, offset)]: the table at place in a program, or prog = first offset and place = sizes, +20 = 0x20 bytes that are no picture"""
    if not prog.startswith('0x'):
        d = T.load(prog); return max((T.table(d, int(place, 16), x) for x in 'LS'), key=len)
    o, out = int(prog, 16), []
    for z in place.split(','):
        if z[0] == '+': o += int(z[1:], 16); continue
        w, h = map(int, z.split('x')); out.append((w, h, o)); o += w * h // 2
    return out


def rgba(a): return Image.fromarray(a.astype(np.uint8)).convert('RGBA')
def grey(im): return np.array(im.convert('L')).astype(int)


def write(im, rect, t, ink, maxs, font=G.R, align='l', **k):
    """rounded letters; the condensed face where they would get small"""
    w = (rect[2] - rect[0], rect[3] - rect[1])
    fit = lambda f: next((z for z in range(maxs, 5, -1) if G.lines(t, f, z, 0, 1.12)[2] <= w[0] and G.lines(t, f, z, 0, 1.12)[3] <= w[1] + z * .15), 6)
    if font == G.R and fit(font) < min(maxs, 20):
        font = G.C
    return G.text(im, rect, t, (ink,) * 3, font=font, align=align, maxs=maxs, hard=False, **k)


def arrow(a, t):
    """dark words in a flat signpost"""
    im = rgba(a); w, h = im.size; r = (17, 5, 60, 43) if a[24, 2] == 0 or a[24, 4] == 0 else (4, 5, 47, 43)
    G.blank(im, (24, 5, 60, 43) if r[0] > 9 else (4, 5, 40, 43), (int(np.bincount(a[8:40, 16:48].reshape(-1)).argmax()),) * 3 + (255,)); write(im, r, t, 255, 20, align='c', stroke=(0, 0, 0), sw=1); return grey(im)


def tab(a, t):
    """small words where the old ones were"""
    im = rgba(a * 0); y, x = np.nonzero(a > 60); write(im, (int(x.min()), int(y.min()) - 1, int(x.max()) + 2, int(y.max()) + 2), t, 255, 15, align='c'); return grey(im)


def words(a, t, align='l'):
    """light letters on nothing: a = upright grey picture"""
    h, w = a.shape; new = np.zeros_like(a); ink = int(a.max()); lines = t.count('\n') + 1
    rows = [y for y in list(range(h - 4, h)) + [0, 1] if (a[y] > 0).mean() > .9]        # rules under or over the words stay
    new[rows] = a[rows]
    x1 = w
    if t.endswith('>'):
        t = t[:-1]; x1 = w - 32; new[:, x1:] = a[:, x1:]
    left = np.nonzero((a[2:h - 4] > 0).any(0))[0]; x0 = min(int(left[0]) if len(left) else 0, 6)
    y1 = h - 4 if rows and rows[0] > 2 else h; im = rgba(new)
    write(im, (0 if align == 'c' else x0, 0, x1 - 1, y1), t, ink, 34 if h == 48 else 24, G.S if h == 48 else G.R, align)
    return grey(im)


def plate(a, t, same=()):
    """light words on a textured plate with a frame; same = the other plates of this size, which share the texture under the words"""
    h, w = a.shape; full = [x for x in range(w) if a[4:h - 4, x].max() > 0]; x0, x1 = full[0], full[-1] + 1
    if (a[8:24, :8] == 0).mean() > .3: x0 += 10       # flagpole at the left of the ship's plates
    box = (x0 + 5, 2, x1 - 7, 27); S = np.stack([a, *same]).astype(float)
    for p in S:
        m = np.zeros(p.shape, bool); m[box[1]:box[3], box[0]:box[2]] = p[box[1]:box[3], box[0]:box[2]] > 150
        g = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(G.ImageFilter.MaxFilter(5))) > 0; p[g] = np.nan
    with warnings.catch_warnings():
        warnings.simplefilter('ignore'); clean = np.nanmedian(S, 0)
    hole = np.isnan(clean); c = a.copy(); r = np.s_[box[1]:box[3], box[0]:box[2]]; c[r] = np.where(hole, 0, clean)[r]; im = rgba(c)
    if hole[r].any():
        im = rgba(np.where(hole, 255, c)); G.inpaint(im, box, lambda p: p.mean(-1) > 200, 1)
    write(im, (box[0], 2, box[2], 27), t, 250, 21, align='c', stroke=(20, 20, 20), sw=1)
    return grey(im)


def plain(a, t, para):
    """white words on black; several lines = text at the left"""
    im = rgba(a * 0); h, w = a.shape; ink = int(a.max() if w > 90 else np.bincount(a[a > 0]).argmax())
    write(im, (4, 1, w - 3, h - 1), t, ink, 26 if para else 24, align='l' if para or 60 < w < 288 else 'c'); return grey(im)


def dial(a, t):
    """two words on the machinery at the sides of a clock"""
    im = rgba(a); light = a[40, 40] > 100 if a.shape[0] == 80 else False
    for x, l in zip((20, 109) if not light else (22, 110), t.split('|')):
        r = (x, 24, x + 31, 56)
        if light: G.blank(im, r, (153,) * 3 + (255,))
        else: G.inpaint(im, r, lambda p: p.mean(-1) > 95, 1)
        write(im, r, l, 34 if light else 221, 18, G.C, 'c')
    return grey(im)


def piece(a, t):
    """big letters of the Tactics sign, one half of the word in each 48 x 48 piece"""
    b = a.copy(); lit = a.max() > 240; b[3:33] = 0; b[(a > 150) if lit else (a > 0) & (a < 60)] = 0; im = rgba(b)
    G.text(im, (0, 4, 48, 34), t, (255,) * 3 if lit else (51,) * 3, (170,) * 3, 1.6, G.C, {'SE': 'r', 'T!': 'l'}.get(t, 'c'), 30, hard=False); return grey(im)


def profile(a, t):
    """character page: white facts at the left (first line = name), a line portrait in a ring at the right, the name again along the ring"""
    b = a.copy(); h, w = a.shape; yy, xx = np.mgrid[:h, :w]; R = 58.5
    ring = lambda cy, cx: np.abs(np.hypot(yy - cy, xx - cx) - R + 2.5) < 2
    cy, cx = max(((cy, cx) for cy in range(55, 86) for cx in range(160, 180)), key=lambda c: np.minimum(a[ring(*c)], 221).mean()); r = np.hypot(yy - cy, xx - cx)
    white = np.array(Image.fromarray(((a > 246) & (xx < 185)).astype(np.uint8) * 255).filter(G.ImageFilter.MaxFilter(3))) > 0
    halo = np.array(Image.fromarray(white.astype(np.uint8) * 255).filter(G.ImageFilter.MaxFilter(5))) > 0; b[white | (r > R - 5.5) | halo & (a < 150)] = 0; edge = np.clip(np.minimum(R - r, r - R + 5) + .5, 0, 1); b = np.maximum(b, (edge * 221).astype(int)); im = rgba(b); D = ImageDraw.Draw(im); L = t.split('\n')
    y = (h - 15 * len(L)) / 2 + 12
    for l in L:
        room = cx - np.sqrt(max(0, R ** 2 - max(0, abs(y - 5 - cy) - 5) ** 2)) - 6; z = next(z for z in range(60, 30, -1) if G.ImageFont.truetype(G.C, z).getlength(l) / 4 <= room)
        m = Image.new('L', (w * 4, 72)); ImageDraw.Draw(m).text((16, 56), l, 255, font=G.ImageFont.truetype(G.C, z), anchor='ls'); m = m.resize((w, 18), Image.LANCZOS); im.paste((255, 255, 255), (0, round(y) - 14), m); y += 15
    f = G.ImageFont.truetype(G.S, 44); n = L[0]; rr = R + 10.5; ang = np.pi / 2 + f.getlength(n) / 4 / rr / 2
    for c in n:
        u = f.getlength(c) / 4 / rr; ang -= u / 2; g = Image.new('L', (96, 96)); ImageDraw.Draw(g).text((48, 56), c, 255, font=f, anchor='ms'); g = g.rotate(np.degrees(np.pi / 2 - ang), Image.BICUBIC).resize((24, 24), Image.LANCZOS)
        im.paste((200, 200, 200), (round(cx + rr * np.cos(ang) - 12), round(cy + rr * np.sin(ang) - 12 - 1)), g); ang -= u / 2
    return grey(im)


@functools.lru_cache(None)
def pictures(only=()):
    out = []
    for (f, prog, place, opt), E in groups():
        if only and f.split('.')[0] not in only:
            continue
        u = T.load(f); base = next((int(o[1:], 16) for o in opt if o[0] == '+'), 0); t = [(w, h, o + base) for w, h, o in layout(prog, place)]
        for k, txt in E.items():
            w, h, o = t[k]
            a = T.pixels(u, w, h, o, 4).astype(int) * 17
            if 'rot' in opt: a = np.rot90(a)
            b = plate(a, txt, [T.pixels(u, w, h, p[2], 4).astype(int) * 17 for p in t if p[:2] == (w, h) and p[2] != o]) if 'plate' in opt else profile(a, txt) if w == 144 and h == 240 else plain(a, txt, h == 128) if 'plain' in opt else dial(a, txt) if 'dial' in opt else piece(a, txt) if 'piece' in opt else arrow(a, txt) if 'arrow' in opt else tab(a, txt) if 'tab' in opt else words(a, txt, 'c' if 'center' in opt else 'l')
            q = np.clip((b + 8) // 17, 0, 15).astype(np.uint8)
            if 'rot' in opt: q = np.rot90(q, -1)
            q = q.reshape(-1); new = bytes(q[::2] << 4 | q[1::2]); out.append((u[o:o + len(new)], new, (f, place, k), a, b))
    return out


def patch(d):
    """every whole copy of a listed picture in d becomes English"""
    d = bytearray(d); n = 0
    for old, new, *_ in sorted(pictures(), key=lambda p: -len(p[0])):
        i = d.find(old)
        while i >= 0:
            d[i:i + len(old)] = new; n += 1; i = d.find(old, i + len(old))
    return bytes(d), n


if __name__ == '__main__':
    os.makedirs('work/gfx', exist_ok=True); S = collections.defaultdict(list)
    for old, new, (f, place, k), a, b in pictures(tuple(sys.argv[1:])): S[f, place].append((k, a, b))
    for (f, place), L in S.items():
        im = Image.new('RGB', (1500, 6000), (80, 0, 80)); D = ImageDraw.Draw(im); x = y = row = 0
        for k, a, b in L:
            if x + a.shape[1] > 1500: x, y, row = 0, y + row + 4, 0
            D.text((x, y), str(k), fill=(255, 255, 0))
            for j, p in enumerate((a, b)): im.paste(Image.fromarray(p.astype(np.uint8)), (x, y + 11 + j * (p.shape[0] + 1)))
            x += a.shape[1] + 5; row = max(row, 2 * a.shape[0] + 12)
        n = 'work/gfx/%s_%s.png' % (f.split('.')[0], place.replace('0x', '')[:12]); im.crop((0, 0, 1500, y + row + 4)).save(n); print(n, len(L))
