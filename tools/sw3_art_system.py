"""System screens (SYSLIST.AFS): title menu, memory card screen, file list, warnings"""
import functools
import numpy as np
from PIL import ImageChops
from sw3_gfx import *

A = 's3d1:SYSLIST.AFS@%s#0'
BLACK, WHITE = (0, 0, 0), (255, 255, 255)
near = G.near


# title menu, cut in two sheets: row 5 runs over both, the others fit in the first
ITEMS = ['New Game', 'Continue', 'Resume Battle', 'Options', 'An Elegant Day in Paris']


def menu(left):
    def op(im):
        clear(im, (0, 0) + im.size); L = Image.new('RGBA', (192, 128), (255, 255, 255, 0))
        for i, t in enumerate(ITEMS): word(L, (2, 1 + i * 24, 162 if i == 4 else 104, 25 + i * 24), t, WHITE, font=C, align='l', maxs=19)
        im.paste(L.crop((0, 0, 128, 128) if left else (128, 0, 192, 128)))
    return op


T[A % '3f5010'], T[A % '3fd810'] = menu(True), menu(False)


@functools.partial(T.__setitem__, A % '541010')
def _(im):
    """プレイするゲームを / 選択してください over four pieces, ・アドベンチャー / ・戦闘"""
    clear(im, (0, 0) + im.size); L = Image.new('RGBA', (192, 24), (150, 44, 44, 0)); word(L, (2, 0, 190, 24), 'Choose the game', (150, 44, 44), font=S, size=17)
    im.paste(L.crop((0, 0, 128, 24)), (0, 0)); im.paste(L.crop((128, 0, 192, 24)), (0, 24)); word(im, (4, 48, 126, 72), 'you want to play', (150, 44, 44), font=S, maxs=17)
    word(im, (3, 80, 102, 104), '• Adventure', WHITE, font=S, align='l', size=16); word(im, (3, 104, 60, 128), '• Battle', WHITE, font=S, align='l', size=16)


def cells(*L):
    """(rect, text, grey?) thin labels of the memory card screen"""
    def op(im):
        for r, t, g in L: clear(im, r)
        for r, t, g in L:
            if t: word(im, r, t, (70, 70, 70) if g else BLACK, font=C, maxs=17 if g else 20)
    return op


T[A % '68a810'] = cells(*[x for y0, y1, g in ((0, 17, 1), (17, 41, 0)) for x in (((224, y0, 392, y1), 'Copy System File', g), ((392, y0, 480, y1), 'Start Game', g))],
                        ((216, 135, 388, 152), 'Import Sakura Wars Data', 1), ((216, 152, 402, 168), 'Import Sakura Wars 2 Data', 1), ((216, 168, 388, 192), 'Import Sakura Wars Data', 0),
                        ((216, 192, 402, 216), 'Import Sakura Wars 2 Data', 0), ((216, 216, 374, 233), 'Delete System File', 1), ((216, 233, 374, 256), 'Delete System File', 0))
T[A % '751810'] = cells(*[x for y0, y1, g in ((0, 17, 1), (17, 41, 0)) for x in (((0, y0, 73, y1), 'Cancel', g), ((78, y0, 236, y1), 'Save System File', g))],
                        ((10, 42, 80, 66), 'Sakura Wars', 0), ((118, 42, 138, 66), '', 0), ((4, 72, 192, 98), 'No system file', 0))


@functools.partial(T.__setitem__, A % '72c810')
def _(im):
    for y in 0, 56: fill(im, (0, y + 10, 56, y + 46), lambda a: a.max(-1) < 175, 1); word(im, (1, y + 12, 55, y + 28), 'Cleared', (66, 36, 16), font=C, size=15); word(im, (1, y + 28, 55, y + 44), 'Characters', (66, 36, 16), font=C, size=13)


@functools.partial(T.__setitem__, A % '64a010')
def _(im):
    fill(im, (52, 166, 196, 210), lambda a: a.max(-1) < 170, 2); word(im, (50, 167, 200, 187), 'An Elegant Day in Paris', (50, 25, 10), font=S, maxs=15); word(im, (64, 189, 114, 209), 'Chips', (50, 25, 10), font=S, size=15)
    clear(im, (93, 0, 137, 14)); word(im, (93, 0, 137, 14), 'Coins', BLACK, font=R, size=12)
    clear(im, (344, 114, 424, 134)); word(im, (344, 114, 424, 134), 'Updated', (110, 50, 50), font=S, size=17); small_logos(im)


def small_logos(im):
    """logos of the three games beside the memory card: the new letters, shrunk"""
    import sw3_art_titles as L
    a, out, _ = L.logo(); word_ = a.copy(); word_.putalpha(ImageChops.multiply(a.getchannel('A'), out)); word_ = word_.crop(out.getbbox())
    full = Image.fromarray(english('s3d1:ADVDATA/EYECATCH/EYEC_DTS01.CBD@4a9e0#2')); full = full.crop(full.getchannel('A').getbbox())
    clear(im, (344, 17, 424, 48)); clear(im, (344, 48, 394, 76)); clear(im, (346, 80, 424, 112))
    for x0, y0, x1, y1, i in (345, 20, 423, 45, word_), (345, 54, 398, 71, word_), (349, 80, 422, 111, full): im.alpha_composite(i.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))


# -file list-, -drama list- (cut in two), -back-, -options-
INK = (62, 36, 10)
def listed(im):
    fill(im, (14, 466, 158, 487), lambda a: a.max(-1) < 105, 2); word(im, (14, 466, 158, 487), '– File List –', INK, font=S, size=14)
    clear(im, (440, 394, 512, 418)); word(im, (440, 394, 512, 418), '– Back –', WHITE, font=R, size=17)
def drama(im):
    listed(im); L = Image.new('RGBA', (144, 20)); L.paste(im.crop((432, 34, 512, 54)), (0, 0)); L.paste(im.crop((432, 90, 496, 110)), (80, 0))
    fill(L, (3, 0, 138, 20), lambda a: a.max(-1) < 105, 2); word(L, (0, 0, 144, 20), '– Drama List –', INK, font=S, size=14); im.paste(L.crop((0, 0, 80, 20)), (432, 34)); im.paste(L.crop((80, 0, 144, 20)), (432, 90))
T[A % '293010'], T[A % '402010'] = drama, listed


@functools.partial(T.__setitem__, A % '334010')
def _(im): clear(im, (120, 451, 256, 474)); word(im, (122, 450, 246, 474), '– Options –', (150, 95, 65), font=R, size=16)


# 謹警
@functools.partial(T.__setitem__, A % 'f1810')
def _(im):
    fill(im, (250, 388, 392, 462), lambda a: (a[..., 0] - a[..., 1] > 40) | (a.max(-1) < 160), 3); word(im, (246, 392, 396, 456), 'WARNING', (196, 68, 80), (96, 48, 66), 2, font=B, maxs=30)


@functools.partial(T.__setitem__, A % '313810')
def _(im):
    L = Image.new('RGBA', (106, 30)); L.paste(im.crop((150, 226, 200, 256)), (0, 0)); L.paste(im.crop((200, 179, 256, 209)), (50, 0))
    fill(L, (0, 3, 106, 30), lambda a: (a.min(-1) > 110) | (a.max(-1) < 50), 1); word(L, (2, 2, 104, 30), 'WARNING', (244, 226, 170), (44, 28, 20), 1.6, font=B, size=17)
    im.paste(L.crop((0, 0, 50, 30)), (150, 226)); im.paste(L.crop((50, 0, 106, 30)), (200, 179))
