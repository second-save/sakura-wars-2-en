"""Memory card screen of Sakura 2: SAKURA1/LCD.ALL, packed runs of 48x32 1-bit frames (1 = dark). English for the six runs with words.   sw2_lcd.py -> work/lcd.png"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = {0x9e: 'CHECKING', 0x1b2: 'NOW LOADING', 0x371: 'LOAD', 0x583: 'SAVE', 0x7b7: 'COPYING', 0xa1c: 'DELETING'}
F = {'A': '6999f99', 'C': '6988896', 'D': 'e99999e', 'E': 'f88e88f', 'G': '6988b96', 'H': '9999f99', 'I': 'e44444e', 'K': '99acaa9', 'L': '888888f', 'N': '9ddbb99', 'O': '6999996',
     'P': 'e99e888', 'S': '788611e', 'T': 'e444444', 'V': '9999966', 'W': '9999bf9', 'Y': '9997117'}


def word(t, tall):
    out = []
    for c in t:
        g = np.unpackbits(np.array([[int(r, 16) << 4] for r in F[c]], np.uint8), axis=1)[:, :3 if c in 'IT' else 4]; out += [g[[0, 1, 1, 2, 3, 4, 5, 5, 6]] if tall else g, np.zeros((9 if tall else 7, 1), np.uint8)]
    return np.concatenate(out[:-1], 1)


def patch(d):
    d = bytearray(d)
    for o, t in RUNS.items():
        u, n = s8c.unpack(bytes(d[o:]), True); a = np.unpackbits(np.frombuffer(u, np.uint8)).reshape(-1, 32, 48).copy(); assert len(a) == 4
        for tall, dx in ((1, 0), (1, -1), (1, 1), (1, -2), (1, 2), (0, 0), (0, -1), (0, 1)):         # the first that packs into the room of the Japanese
            b = a.copy()
            for f in b:
                if ' ' in t:
                    f[12:23, :21] = 0; f[22:31] = 0
                    for w, y in zip(t.split(), (13, 23)): g = word(w, False); f[y:y + 7, 3 + dx:3 + dx + g.shape[1]] = g
                else:
                    assert f[13].any() and f[30].any(); f[15:29] = 0; g = word(t, tall); x = (48 - g.shape[1]) // 2 + dx; f[17 + (not tall):, x:x + g.shape[1]][:len(g)] = g
            p = s8c.pack(np.packbits(b).tobytes(), bytes(d[o:o + 64]))
            if len(p) <= n: break
        assert len(p) <= n; d[o:o + n] = p.ljust(n, b'\0')
    return bytes(d)


if __name__ == '__main__':
    d = patch(open(ROOT + '/work/s2d1/SAKURA1/LCD.ALL', 'rb').read())
    a = np.concatenate([np.concatenate(list(np.pad(np.unpackbits(np.frombuffer(s8c.unpack(d[o:]), np.uint8)).reshape(-1, 32, 48), ((0, 0), (1, 1), (1, 1)), constant_values=1)), 1) for o in RUNS])
    Image.fromarray((255 - a * 255).astype(np.uint8)).resize((a.shape[1] * 4, a.shape[0] * 4), 0).save(ROOT + '/work/lcd.png')
