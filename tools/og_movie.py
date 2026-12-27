"""Subtitles for the films of Oogami from text/og/movies.tsv (name, from, to, text; | = new line): og_movie.py NAME SRC DST | og_movie.py NAME SRC --preview OUT.png SEC..
MULTI holds three camera views on top of each other: each gets the subtitles."""
import os, sys
import numpy as np
from PIL import Image, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfd, sw3_movie as S, sw3_art_titles as A
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def subs(name):
    L = [l.rstrip('\n').split('\t') for l in open(ROOT + '/text/og/movies.tsv', encoding='utf-8') if l.strip() and l[0] != '#']
    return [(float(a), float(b), t) for n, a, b, t in L if n == name]


class Edit:
    def __init__(s, name, src):
        w, h, s.fps = sfd.info(open(src, 'rb').read()); s.n = 3 if name == 'MULTI' else 1; h //= s.n; z = h * 27 / 480; F = ImageFont.truetype(A.R, round(z * 4)); s.h = h
        s.subs = [(round(a * s.fps), round(b * s.fps), S.layer(t.split('|'), F, h * 446 / 480 - z * 1.12 * t.count('|'), z * 1.12, h * 2.2 / 480, w, h)) for a, b, t in subs(name)]
        for (_, b, _), (a, _, _) in zip(s.subs, s.subs[1:]): assert a >= b, (name, a / s.fps)

    def __call__(s, n, fr):
        for a, b, L in s.subs:
            if a <= n < b: return np.concatenate([S.M.draw(fr[i * s.h:(i + 1) * s.h].astype(np.float32), L, (255, 255, 255), (0, 0, 0)) for i in range(s.n)]).clip(0, 255).astype('uint8')


if __name__ == '__main__':
    name, src, dst = sys.argv[1:4]; e = Edit(name, src)
    if dst == '--preview':
        want = {round(float(x) * e.fps) for x in sys.argv[5:]}; P = [Image.fromarray(f if (r := e(n, f)) is None else r) for n, f in zip(range(max(want) + 1), sfd.frames(src)) if n in want]
        P = [p.resize((480, 360 * e.n)) for p in P]; o = Image.new('RGB', (480 * min(3, len(P)), 360 * e.n * -(-len(P) // 3)))
        for i, p in enumerate(P): o.paste(p, (i % 3 * 480, i // 3 * 360 * e.n))
        o.save(sys.argv[4])
    else: sfd.patch(src, dst, e)
