"""Two Sakura 2 pictures that need their background mended: the game over plates (GOVERKV1/GOVERTV1.CMP) and the page of additional performances (PBOOK_FL91A.CMP).
sw2_pages.py -> work/pages.png"""
import functools, glob, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c, sw1_gfx as G
from sw2_bg import rgb1555
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AT, W, PLATES = 627200, 352, ((41, 'Retry'), (101, 'Back to Title'), (169, 'Retry'), (228, 'Back to Title'))       # 16-bit big-endian strip, plate rows


def mend(a, m):
    """fills the masked pixels from around them; even and odd rows apart, the plates are striped"""
    a = a.astype(float)
    for k in (0, 1):
        z, q = a[k::2], m[k::2]; z[q] = z[~q].mean(0)
        for _ in range(600):
            p = np.pad(z, ((1, 1), (1, 1), (0, 0)), 'edge'); z[q] = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)[q]
        a[k::2] = z
    return a


def over(u):
    v = np.frombuffer(u, '>u2').copy(); s = v[AT // 2:]; s = s[:len(s) // W * W].reshape(-1, W)
    for y, t in PLATES:
        old = s[y:y + 42, :226].copy(); a = rgb1555(old); ink = a.min(-1) > 175; m = np.zeros_like(ink)
        assert ink.mean() > .03
        for dy in range(-1, 5):
            for dx in range(-1, 5): m |= np.roll(ink, (dy, dx), (0, 1))
        m[:2] = m[-2:] = False; m[:, 222:] = False
        im = Image.fromarray(np.where(m[..., None], mend(a, m), a).astype(np.uint8)).convert('RGBA')
        for d, c in ((2, (0, 0, 0)), (0, (255, 255, 255))): G.text(im, (4 + d, 2 + d, 220 + d, 38 + d), t, c, font=G.R, maxs=29, hard=False)
        n = np.array(im.convert('RGB')).astype(int) >> 3; new = (n[..., 0] << 10 | n[..., 1] << 5 | n[..., 2]) | old & 0x8000
        s[y:y + 42, :226] = np.where((np.array(im.convert('RGB')) == a).all(-1), old, new)
    v[AT // 2:][:s.size] = s.ravel(); return v.tobytes()


def twiddle(n):
    y, x = np.mgrid[:n, :n]; m = np.zeros((n, n), int)
    for b in range(10): m |= (y >> b & 1) << 2 * b | (x >> b & 1) << 2 * b + 1
    return m


@functools.lru_cache(None)
def palette():
    p = np.frombuffer(open(ROOT + '/work/s2d2/SAKURA1/PBOOK_FL91.PAL', 'rb').read(), '>u2').astype(int); return np.stack([p & 31, p >> 5 & 31, p >> 10 & 31], 1) * 255 // 31


def page(u):
    assert u[:4] == b'PVRT'; M, P = twiddle(512), palette(); b = np.frombuffer(u, np.uint8).copy(); q = b[16:16 + 524288].reshape(2, -1); a = np.concatenate([q[0][M], q[1][M]], 1); old = a.copy()
    a[9:52, 28:325] = a[229:272, 28:325]; a[32:52, 460:556] = a[272:292, 460:556]                 # plain paper
    im = Image.fromarray(P[a].astype(np.uint8)).convert('RGBA'); ref = np.array(im)
    G.text(im, (32, 12, 330, 50), 'Additional Performances', (255, 255, 255), stroke=(90, 30, 30), sw=1, font=G.S, align='l', maxs=27, hard=False)
    st = Image.new('RGBA', (120, 30), (150, 40, 40, 255)); st.paste((0, 0, 0, 0), (1, 1, 119, 29)); w = Image.new('RGBA', st.size, (110, 30, 30, 0))
    G.text(w, (4, 2, 116, 28), 'CONFIDENTIAL', (110, 30, 30), font=G.C, maxs=20, hard=False); st.alpha_composite(w)
    st = st.rotate(9, expand=True, resample=Image.BICUBIC); im.alpha_composite(st, (332, 10))
    G.text(im, (456, 30, 556, 50), 'Grand Imperial Theater', (90, 20, 20), font=G.S, align='r', maxs=15, hard=False)
    n = np.array(im); ch = (n[..., :3] != ref[..., :3]).any(-1); used = np.unique(old[8:345, 12:560])
    a[ch] = used[((n[ch][:, None, :3].astype(int) - P[used][None]) ** 2).sum(-1).argmin(1)]
    q[0][M], q[1][M] = a[:, :512], a[:, 512:]; return b.tobytes(), old, a


def patch(name, u): return over(u) if 'GOVER' in name else page(u)[0]


if __name__ == '__main__':
    L = lambda n: s8c.unpack(open(sorted(glob.glob('%s/work/s2d?/*/%s.CMP' % (ROOT, n)))[0], 'rb').read())
    V = lambda u: rgb1555(np.frombuffer(u[AT:AT + W * 285 * 2], '>u2').reshape(-1, W)); _, o, a = page(L('PBOOK_FL91A')); P = palette()
    sh = Image.new('RGB', (1080, 1000))
    for i, n in enumerate(('GOVERKV1', 'GOVERTV1')): sh.paste(Image.fromarray(np.concatenate([V(over(L(n))), V(L(n))][:1])), (i * 360, 0))
    sh.paste(Image.fromarray(P[o[:345, :570]].astype(np.uint8)).crop((0, 0, 570, 80)), (0, 300)); sh.paste(Image.fromarray(P[a[:345, :570]].astype(np.uint8)), (0, 390)); sh.save('work/pages.png')
