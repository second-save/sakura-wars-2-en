"""Buttons of the viewers (extras) and of the Kinematron screen"""
import functools
import numpy as np
from sw3_gfx import *

V = 's3d1:ADVDATA/APPEND/%s.CBD@%s'
BLACK, WHITE = (0, 0, 0), (235, 240, 255)


def bar(im, r):
    """lettering of a button away: each line runs from the colour at its left end to the one at its right end"""
    a = np.array(im); x0, y0, x1, y1 = r; t = np.linspace(0, 1, x1 - x0)[:, None]
    for y in range(y0, y1): a[y, x0:x1] = np.round(a[y, x0 - 1] * (1 - t) + a[y, min(x1, a.shape[1] - 1)] * t)
    im.paste(Image.fromarray(a))


def button(*L, ink=BLACK, font=R, t='Back', size=22, **k):
    def op(im):
        for r in L: bar(im, r); word(im, r, t, ink, font=font, size=size, **k)
    return op


T[V % ('EBG_V', '0#0')] = button((537, 409, 600, 438), ink=WHITE, font=S)
T[V % ('MOVIE_V', '0#0')] = button((537, 409, 600, 438), ink=WHITE, font=S)
T[V % ('EBG_V', '61954#0')] = button((5, 69, 67, 99), ink=WHITE, font=S)
T[V % ('MODEL_V', '5b4c4#2')] = button((5, 5, 67, 31), (5, 41, 67, 67), ink=WHITE, font=S)
T[V % ('HISSATU_V', '0#0')] = button((535, 408, 600, 439))
T[V % ('LOVEATTACK_V', '1efac#0')] = button((53, 9, 119, 37), font=B)
T[V % ('SOUND_V', '0#0')] = button((502, 412, 561, 435))
T[V % ('SOUND_V', '20194#0')] = button((61, 86, 121, 106))


@functools.partial(T.__setitem__, V % ('HISSATU_V', '8e04c#3'))
def _(im):
    a = np.array(im); a[10:40, 8:64] = a[10:40, 6:7]; im.paste(Image.fromarray(a)); fill(im, (17, 48, 26, 63), lambda a: a.max(-1) < 90, 1); fill(im, (32, 48, 44, 60), lambda a: a.max(-1) < 90, 1); word(im, (8, 10, 72, 40), 'Back', BLACK, size=22)


@functools.partial(T.__setitem__, V % ('MODEL_V', '5b4c4#0'))
def _(im):
    L = Image.new('RGBA', (184, 26)); L.paste(im.crop((108, 8, 256, 34)), (0, 0)); L.paste(im.crop((0, 135, 36, 161)), (148, 0))
    bar(L, (4, 0, 180, 26)); word(L, (6, 0, 178, 26), 'L/R Triggers: Rotate', BLACK, font=S, maxs=18); im.paste(L.crop((0, 0, 148, 26)), (108, 8)); im.paste(L.crop((148, 0, 184, 26)), (0, 135))


@functools.partial(T.__setitem__, V % ('EBG_V', '61954#3'))
def _(im):
    ink = (56, 24, 12)
    for r, t in ((12, 14, 62, 46), 'Prev'), ((128, 14, 182, 46), 'Next'), ((56, 50, 182, 82), 'Hide Menu'): fill(im, r, lambda a: a.max(-1) < 120, 2); word(im, r, t, ink, font=S, size=20)


@functools.partial(T.__setitem__, 's3d1:ADVDATA/CINEMA/ICT.CBD@0#0')
def _(im):
    for r, t in ((481, 373, 543, 397), 'Start'), ((481, 415, 543, 439), 'Exit'): bar(im, r); word(im, r, t, (236, 226, 206), font=R, size=19)


@functools.partial(T.__setitem__, 's3d1:ADVDATA/CINEMA/ACT_MD.CCL@0#0')
def _(im):
    for r, t in ((193, 149, 218, 160), 'Start'), ((193, 166, 218, 177), 'Exit'): bar(im, r); word(im, r, t, (236, 226, 206), font=B, size=9)
