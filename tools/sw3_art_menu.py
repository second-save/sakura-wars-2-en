"""Menus of the adventure part"""
import functools
import numpy as np
from sw3_gfx import *

NAMES = ['Erica', 'Glycine', 'Lobelia', 'Coquelicot', 'Hanabi', 'Grand Mère', 'Mell', 'Cie']
BROWN = (70, 38, 22)
def ict(right):
    def op(im):
        cell = im.crop((132, 226, 253, 254))
        for y in range(8):
            im.paste(cell, (4, y * 32 + 2)); im.paste(cell, (132, y * 32 + 2)); word(im, (6, y * 32 + 4, 122, y * 32 + 28), NAMES[y], BROWN, font=S, size=20)
            if y < len(right): word(im, (133, y * 32 + 2, 252, y * 32 + 30), right[y], BROWN, font=S, size=14 if '\n' in right[y] else 18, lead=.95)
    return op


for n, t in ('3ffdc', ['Imperial CR', 'Capital News', 'Paris News', 'Paris Wide', 'Crystal of\nDestiny']), ('454a0', ['Homepage', 'Download', 'Watch Drama', 'Explanation']): T['s3d1:ADVDATA/CINEMA/ICT.CBD@%s#0' % n] = ict(t)
FLOORS = ['1st Floor', 'Shower Room', 'Storeroom', "Lobelia's Room", 'Command Room', 'Hangar']
for n in 0, 1: T['s3d1:ADVDATA/ELEVATOR.CSD@1b0c#%d' % n] = rows(FLOORS, 18, 14, 150, 20, 32, dark(70 if n == 0 else 26), (20, 8, 0), 18, grow=1)
T['s3d1:ADVDATA/EYECATCH/EYEC_DTS01.CBD@4a9e0#3'] = both(lambda im: clear(im, (24, 2, 48, 164)), rows(['Save', 'Squad Status', 'Options', 'Return to Title', 'Resume Game'], 44, 4, 184, 30, 32, None, (255, 255, 255), 23, font=K, align='l'))
Q = 's3d1:ADVDATA/EYECATCH/TAIN_DTS.CBD@3fec8'


@functools.partial(T.__setitem__, Q + '#3')
def _(im):
    old = im.copy(); clear(im, (0, 0, 118, 252))
    for i, t in enumerate(['Hanabi', 'Erica', 'Glycine', 'Coquelicot', 'Lobelia', 'Ogami']): word(im, (8, 10 + i * 40, 116, 40 + i * 40), t, (144, 238, 144) if t == 'Ogami' else (255, 144, 255), (0, 0, 0), 1.6, align='l', font=S, size=20)


def narrow(t, x, y, h, ink):
    """level words on a narrow plate"""
    def op(im): fill(im, (x, y, x + 22, y + h), lambda a: (np.ptp(a, -1) > 60) | (a.max(-1) < 130), 1); word(im, (x - 1, y, x + 23, y + h), t, ink, (0, 0, 0), 1.2, font=C, maxs=13, lead=1.1)
    return op


WHITE = (255, 255, 255)
T[Q + '#1'] = both(narrow('Capt.', 213, 62, 56, (255, 255, 120)), narrow('Vice\nCapt.', 21, 158, 56, (176, 160, 255)))
