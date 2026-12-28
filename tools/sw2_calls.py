"""Two pictures of Sakura 2 outside the picture tables: the page flip of the menu between chapters (T_MARK.CMP: 7 x 8 tiles with the menu lines on them) and the brushed calls One! Two! Three! of
Sakura's minigame (texture packed inside MGSKDATA.CMP at 0x38800). patch(file name, unpacked data) -> data.   sw2_calls.py -> work/calls.png"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c
FONT = 'fonts/KaushanScript-Regular.ttf'
LUT = np.array([0, 107, 137, 153, 174, 189, 228, 235, 241, 250, 253, 253, 254, 255, 255, 255], np.uint8)       # 4-bit lettering of the menu -> the same shade on the panel
CALLS = {'One!': [(0, 322, 220, 385), (228, 322, 448, 385), (4, 610, 224, 674), (228, 676, 448, 738), (452, 690, 672, 752)],
         'Two!': [(498, 8, 720, 86), (722, 8, 944, 86), (0, 410, 222, 482), (226, 410, 448, 482), (672, 682, 894, 758)],
         'Three!': [(498, 100, 720, 186), (722, 100, 944, 186), (624, 580, 846, 664), (2, 692, 224, 777), (226, 757, 448, 840)]}
AT = 0x38800


def menu(d):
    d = bytearray(d); im = np.frombuffer(bytes(d[114688:114688 + 224 * 256]), np.uint8).reshape(256, 224).copy(); o = 172032
    for r, w in enumerate((160, 160, 160, 160, 192)):
        b = np.frombuffer(bytes(d[o:o + w * 16]), np.uint8); q = np.stack([b >> 4, b & 15], -1).reshape(32, w); o += w * 16
        s = im[32 + 32 * r:64 + 32 * r, (32 if w == 160 else 16):][:, :w]; s[q > 0] = LUT[q[q > 0]]
    for k in range(56):
        y, x = k // 7 * 32, k % 7 * 32; d[57344 + 1024 * k:58368 + 1024 * k] = im[y:y + 32, x:x + 32].tobytes()
    return bytes(d)


def order(n):
    y, x = np.mgrid[:n, :n]; m = np.zeros((n, n), int)
    for b in range(10): m |= (y >> b & 1) << 2 * b | (x >> b & 1) << 2 * b + 1
    return m


def slash(d):
    m, used = s8c.unpack(d[AT:], True); assert m[:4] == b'PVRT' and struct.unpack_from('<2H', m, 12) == (1024, 1024); t = order(1024)
    b = np.frombuffer(m, np.uint8, 524288, 16); a = np.stack([b & 15, b >> 4], -1).reshape(-1)[t]
    for txt, B in CALLS.items():
        for x0, y0, x1, y1 in B:
            c = a[y0:y1, x0:x1]; ys, xs = np.nonzero(c); y0, y1, x0, x1 = y0 + ys.min(), y0 + ys.max() + 1, x0 + xs.min(), x0 + xs.max() + 1; c = a[y0:y1, x0:x1]; h, w = c.shape
            dark = np.bincount(c[-3:][c[-3:] > 0]).argmax(); fill = [np.bincount(r[(r > 0) & (r != dark)]).argmax() if ((r > 0) & (r != dark)).sum() > 3 else 0 for r in c]; good = [i for i, v in enumerate(fill) if v]
            fill = [fill[min(good, key=lambda j: abs(j - i))] for i in range(h)]
            f = next(f for z in range(400, 60, -4) if (f := ImageFont.truetype(FONT, z)) and (q := f.getbbox(txt)) and q[2] - q[0] <= (w - 6) * 4 and q[3] - q[1] <= (h - 4) * 4); q = f.getbbox(txt)
            g = Image.new('L', (w * 4, h * 4)); ImageDraw.Draw(g).text(((w * 4 - 12 - q[2] - q[0]) // 2, (h * 4 - 12 - q[3] - q[1]) // 2), txt, 255, font=f); g = np.array(g.resize((w, h), Image.BOX)) > 110
            s = np.zeros_like(g); s[3:, 3:] = g[:-3, :-3]; s[1:, 1:] |= g[:-1, :-1]; s[2:, 2:] |= g[:-2, :-2]; c[:] = np.where(g, np.array(fill)[:, None], np.where(s, dark, 0))
    v = np.zeros(1 << 20, np.uint8); v[t] = a; p = s8c.pack(m[:16] + (v[::2] | v[1::2] << 4).tobytes() + m[16 + 524288:], d[AT:AT + 8]); assert len(p) <= 0x45800 - AT, len(p)
    return d[:AT] + p.ljust(0x45800 - AT, b'\0') + d[0x45800:]


def patch(name, d): return menu(d) if name == 'T_MARK.CMP' else slash(d) if name == 'MGSKDATA.CMP' else d


if __name__ == '__main__':
    import sw2_gfx
    u = lambda f: sw2_gfx.patch(s8c.unpack(open('work/s2d1/' + f, 'rb').read()))[0]
    m = menu(u('SAKURA1/T_MARK.CMP')); g = np.frombuffer(m[57344:57344 + 57344], np.uint8).reshape(8, 7, 32, 32).transpose(0, 2, 1, 3).reshape(256, 224)
    s = s8c.unpack(slash(u('SAKURA3/MGSKDATA.CMP'))[AT:]); b = np.frombuffer(s, np.uint8, 524288, 16); a = np.stack([b & 15, b >> 4], -1).reshape(-1)[order(1024)] * 17
    o = Image.new('L', (1260, 1024)); o.paste(Image.fromarray(a.astype(np.uint8)), (0, 0)); o.paste(Image.fromarray(g), (1030, 0)); o.save('work/calls.png')
