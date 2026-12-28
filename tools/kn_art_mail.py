"""Kinematron: pictures of the mail screens in English (EVENT, FILE, GUIDE, INDEX, KEY, LATER, MENU_SEL, MR, MSE_SEA1, MW, M_TITLE00).
pictures(read) -> {file: new bytes}. Run: before / after sheets work/kns/mail-*.png and checks."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import ex, og_adc, sw1_gfx as G
R, B, S, K, C = G.R, G.B, G.S, G.K, G.C
DIR = 'LH_MAILER/IMAGE/'; Q = 4
BLACK, WHITE, GREY, NIGHT = (0, 0, 0), (255, 255, 255), (68, 68, 68), (51, 42, 42)
T = {}          # file -> [(clear, draw)]; every place is cleared before the first word is drawn


TEXTURE = dict(MW_TI01=23, MW_TI02=24, MW_ME06=25, MW_ME03=26, MSE_SEA1=29, MW_SUB=34, MW_ME01=35, MR_SUB=40, MR_NEW=44, MR_BAG=45, MR_SAVE=46, MW_ORI=47, MW_ORI_MSG=50, MW_SIGN=51, INDEX01=52, INDEX02=53, FILE10=63, FILE02AC4=64,
               FILE03C4=65, FILE04=66, FILE05C4=67, FILE06C4=68, FILE07C4=69, FILE08C4=70, FILE09C4=71, FILE_SUBC=72, LATER02=84, LATER01=91, MW_ME04=91)
PIECES = {}          # texture number -> rectangles the program cuts out (table in 1ST_READ.BIN: x, y, w, h, texture, piece)
_exe = open(ex.ROOT + '/work/kn/1ST_READ.BIN', 'rb').read()
for _i in range(0x2047cc, 0x2102d4, 24): _x, _y, _w, _h, _t, _ = struct.unpack_from('<6h', _exe, _i); PIECES.setdefault(_t, []).append((_x, _y, _x + _w, _y + _h))
def bottom(f, x, y):
    """lower edge of the lowest-lying smallest piece around a dot"""
    return min((q[3] for q in PIECES[TEXTURE[f]] if q[0] <= x < q[2] and q[1] <= y < q[3]), default=512) if f in TEXTURE else 512


def width(t, font, z, sw=0): return ImageFont.truetype(font, z * Q).getlength(t) / Q + 2 * sw


def squeeze(texts, font, z, room, sw=0, least=.74):
    f = min(1, room / max(width(t, font, z, sw) for t in texts))
    if f < least: print('narrow', texts, round(f, 2))
    return f


def letters(im, x, base, t, z, fill, font=R, stroke=None, sw=0, f=1, align='l', shadow=None, tall=1, fat=0):
    """one line at the baseline, narrowed by f; fill = colour or (top, bottom)"""
    F = ImageFont.truetype(font, z * Q); w = F.getlength(t); P = 12 * Q; H = int(z * 2.4) * Q; up = int(z * 1.5) * Q
    m, o = (Image.new('L', (int(w) + 2 * P, H)) for _ in 'ab')
    ImageDraw.Draw(m).text((P, up), t, 255, font=F, anchor='ls', stroke_width=round(fat * Q))
    if stroke: ImageDraw.Draw(o).text((P, up), t, 255, font=F, anchor='ls', stroke_width=round((sw + fat) * Q))
    wide = w * f / Q; left = x - {'l': 0, 'c': wide / 2, 'r': wide}[align]
    def lay(i):          # exact place at Q times the size, then down
        L = Image.new('L', (im.width * Q, 80 * Q)); i = i.resize((round(i.width * f), round(H * tall)), Image.LANCZOS); L.paste(i, (round((left * Q) - P * f), round(50 * Q - up * tall))); return L.resize((im.width, 80), Image.BOX)
    m, o = lay(m), lay(o) if stroke else None; y = base - 50; g = [fill, fill] if isinstance(fill[0], int) else fill; ch = z * .75 * tall
    col = Image.fromarray(np.uint8([[tuple(g[0][c] + (g[1][c] - g[0][c]) * min(1, max(0, (r - 50 + ch) / ch)) for c in range(3)) + (255,)] * im.width for r in range(80)]), 'RGBA')
    def put(mask, c, dx=0, dy=0): L = c.copy() if isinstance(c, Image.Image) else Image.new('RGBA', col.size, c + (255,)); L.putalpha(mask); over(im, L, dx, y + dy)
    if shadow: put(o or m, shadow[2], shadow[0], shadow[1])
    if stroke: put(o, stroke)
    put(m, col)


def over(im, L, x, y):
    box = (x, max(0, y), x + L.width, y + L.height); P = Image.new('RGBA', im.size, L.getpixel((0, 0))[:3] + (0,)); P.paste(L, (x, y)); im.alpha_composite(P)


def mode(im, r): return G.mode(im, r)
def plate(im, r, c=None):
    """paint the plate in r (not what is transparent) with c, or with its own colour: the most common one that isn't white"""
    a = np.array(im); q = a[max(0, r[1]):r[3], max(0, r[0]):r[2]]; on = q[..., 3] > 120
    if c is None: v, n = np.unique(q[on & (q.min(2) < 190)], axis=0, return_counts=True); c = tuple(v[n.argmax()])
    q[on] = tuple(c[:3]) + (255,); im.paste(Image.fromarray(a))
def clean(r, c=None): return lambda im: im.paste(c or mode(im, r), r)
def cover(r, c=None): return lambda im: plate(im, r, c)
def add(f, clear, draw): T.setdefault(f, []).append((clear, draw))


def block(f, x0, x1, bottoms, texts, align='c', h=22, kind='o', font=R, fill=BLACK, z=None, room=None, icon=False):
    """lines of Japanese with ink from x0 to x1 and the given bottoms (h dots high) -> English lines on the same baselines; kind o = white outline on nothing, p = on a plate of one colour"""
    texts = texts.split('|') if isinstance(texts, str) else texts; assert len(texts) == len(bottoms); z = z or (22 if h == 22 else 18); sw = 2 if kind == 'o' else 0; low = 3 if h == 22 else 2
    X0, X1 = x0 - (3 if align != 'l' else 0), (x1 + 3 if room is None else x0 + room); q = squeeze([t for t in texts if t] or ['i'], font, z, X1 - X0)
    def clear(im):
        for b in bottoms:
            r = max(0, x0 - (1 if icon else 4)), max(0, b - h - 4), min(im.width, x1 + 5), min(im.height, b + (4 if kind == 'o' else 2))
            if kind == 'o': im.paste((255, 255, 255, 0), r)
            else: plate(im, r, WHITE)
    def tail(t): return ImageFont.truetype(font, z * Q).getbbox(t, anchor='ls')[3] / Q + sw          # below the baseline
    lift = max([0] + [int(np.ceil(b - low + tail(t) - bottom(f, (x0 + x1) // 2, b - 8))) for b, t in zip(bottoms, texts) if t]); assert lift < 5, (f, texts, lift)
    if f == 'GUIDE': lift = 1          # its plates end just below the letters
    low += lift
    def draw(im):
        for b, t in zip(bottoms, texts):
            if t: letters(im, {'l': x0 + (.5 if kind == 'p' else 0), 'c': (x0 + x1) / 2, 'r': x1}[align], b - low, t, z, fill, font, WHITE if kind == 'o' else None, sw, q, align)
    add(f, clear, draw)


def small(f, x0, x1, b, t, **k): block(f, x0, x1, [b] if isinstance(b, int) else b, t, 'l', 17, 'p', **k)


def button(f, cx, bottom, t, half, step=32, dark=(0, 1), font=R, z=18, light=WHITE):
    """the three states of a button: plate of one colour, dark letters (states in `dark`) or light ones"""
    q = squeeze([t], font, z, 2 * half - 2)
    for i in range(3):
        b = bottom + i * step; r = cx - half, b - 19, cx + half, b + 2
        add(f, clean(r), lambda im, b=b, i=i: letters(im, cx, b - 2, t, z, BLACK if i in dark else light, font, f=q, align='c'))


# --- the girls: new things have arrived --------------------------------------------------------------------------------------
L, ST, A = 'letter paper', 'stamps', 'albums'
def said(new, one, many, last, use1, use, look):
    """lines for the sets (L ST), (L), (ST), (A), (L A), (ST A), (L ST A)"""
    return [[new + 'letter paper and stamps', many, use], [new + L, one, use1]], [[new + ST, many, use], [new + A, many, look], [new + 'letter paper and albums', many, use], [new + 'stamps and albums', many, use], [new + 'letter paper, stamps', last, use]]


GIRLS = [
    said('New ', 'seems to have arrived.', 'seem to have arrived.', 'and albums have arrived.', "Let's use it right away!", "Let's use them right away!", "Let's look at them now!"),
    said('New ', 'has arrived, I see.', 'have arrived, I see.', 'and albums have arrived.', 'Do let us use it at once.', 'Do let us use them at once.', 'Do let us see them at once.'),
    said('New ', 'appears to have arrived.', 'appear to have arrived.', 'and albums have arrived.', 'Let us use it at once.', 'Let us use them at once.', 'Let us view them at once.'),
    ([['We got new letter paper', 'and new stamps!', "Hurry, let's use them!"], ['We got some more', 'new letter paper!', "Hurry, let's use it!"]],
     [['We got some more', 'new stamps!', "Hurry, let's use them!"], ['We got some more', 'new albums!', "Hurry, let's see them!"], ['We got new letter paper', 'and new albums!', "Hurry, let's use them!"], ['We got new stamps', 'and new albums!', "Hurry, let's use them!"], ['We got new letter paper,', 'stamps and albums!', "Hurry, let's use them!"]]),
    said('New ', 'just showed up, looks like!', 'just showed up, looks like!', 'and albums just showed up!', 'Why not give it a whirl?', "Why not give 'em a whirl?", "Why not have a look at 'em?"),
    said('New ', 'just got here!', 'just got here!', 'and albums just got here!', "C'mon, let's use it!", "C'mon, let's use 'em!", "C'mon, let's check 'em out!"),
    said('New ', 'is heeere!', 'are heeere!', 'and albums are heeere!', "Let's use it riiight away!", "Let's use them riiight away!", "Let's see them riiight away!"),
    said('New ', 'has arrived.', 'have arrived.', 'and albums have arrived.', 'You should use it.', 'You should use them.', 'You should look at them.')]
for n, two in enumerate(GIRLS, 1):
    for f, sets in zip(('EVENT01_%d' % n, 'EVENT02_%d' % n), two):
        # the widest Japanese lines go from 3 to 306
        for i, t in enumerate(sets): block(f, 3, 306, [29 + 100 * i, 60 + 100 * i, 90 + 100 * i], t)

# --- memory card -------------------------------------------------------------------------------------------------------------
BACK, SUB = 'Go back to the previous screen', 'Open submenu'
def guide(f, plus=None, a=None, b=None, back=None, x=(28, 26, 26), end=302, **k):
    for at, t, y in ((x[0], 'Choose', plus), (x[1], 'Confirm', a), (x[2], 'Cancel', b), (x[2], BACK, back)):
        if y: small(f, at, at + 64 if t == 'Choose' else at + 107 if t == 'Confirm' else end, y, t, icon=True, **k)


F = 'FILE02AC4'
small(F, 3, 145, [20, 42], 'Please choose a|memory card.'); small(F, 179, 339, [20, 42], 'Please choose a|file to delete.'); small(F, 4, 235, 64, 'Please choose a file.')
small(F, 3, 180, [86, 108], 'Please choose a|file to copy.'); small(F, 223, 454, [86, 108], 'Please choose a memory|card to copy to.')
guide(F, 130, 153, None, 175); block(F, 2, 381, [205], 'Really delete it?'); block(F, 2, 217, [236, 266], 'The file was|deleted successfully.'); block(F, 222, 435, [236, 266], 'The file was|copied successfully.')
small(F, 63, 146, 289, 'Open', icon=True); small(F, 4, 146, 312, 'submenu'); small(F, 30, 259, 334, SUB, icon=True); small(F, 30, 259, 356, SUB, icon=True); small(F, 63, 292, 379, SUB, icon=True); guide(F, 424, 447, 469, 401)
PORT, SOCKET, WAIT = 'Control Port', 'Expansion Socket', '- please wait.'
def port(f, what, line, y, left, right, tail=WAIT):
    """'... Control Port' [letter] 'Expansion Socket' [number]: the program puts letter and number after line 1 and into the gap of line 2"""
    block(f, *line, [y[0]], what + ' Control Port', 'r'); block(f, *left, [y[1]], SOCKET, 'r'); block(f, *right, [y[1]], tail, 'l')
def warn(f, x, y): block(f, x, x + 386, y, 'Do not turn off the power or|remove the memory card, or|the file may be damaged.')
def short(f, x0, x1, what, y, left, right, last, room, y2):
    block(f, x0, x1, [y[0]], 'Not enough room for this %s:' % what); block(f, *left, [y[1]], 'You need', 'r'); block(f, *right, [y[1]], 'more free blocks.', 'l'); block(f, last, last + 359, y2, 'Save to another memory card|or free up some blocks.')
F = 'FILE03C4'
port(F, 'Deleting file from', (15, 347), (25, 55), (10, 175), (209, 374)); warn(F, 3, [83, 114, 144])
port(F, 'Copying file to', (16, 348), (173, 202), (10, 175), (210, 374)); warn(F, 3, [232, 262, 292])
block(F, 1, 430, [361, 391], 'An error occurred while deleting|the file. Please delete it again.'); block(F, 1, 454, [462, 491], 'An error occurred while copying|the file. Please copy it again.')
F = 'FILE05C4'
block(F, 4, 336, [26], 'You may turn off the power now.'); block(F, 3, 335, [58, 88, 118], 'There is a VM game on the card.|If deleted, it cannot be played.|Overwrite it?')
block(F, 2, 359, [148, 183, 218], 'The card holds a VM game saved|by another application, so this|one cannot be saved.')
block(F, 66, 373, [246], 'A system file will be created.'); block(F, 2, 442, [276, 306, 335], 'The system file needs a memory card|with 6 free blocks.|Create it?')
block(F, 2, 456, [366, 401], 'A group with this name already exists.|That file cannot be loaded.'); block(F, 0, 477, [432, 467], 'A file with this group name|already exists. Overwrite it?')
F = 'FILE06C4'
block(F, 2, 383, [24, 54], 'A system file was found.|Overwrite it?'); block(F, 28, 384, [84, 118], 'Please insert a memory card|into the controller.')
port(F, 'Saving system file to', (2, 430), (149, 179), (45, 210), (245, 385)); warn(F, 27, [209, 238, 268])
short(F, 25, 453, 'system file', (297, 326), (3, 170), (261, 475), 60, 0, [356, 387]); block(F, 3, 432, [455, 485], 'An error occurred while saving|the file. Please save it again.')
F = 'FILE07C4'
block(F, 2, 288, [26, 56], 'The system file was|saved successfully.'); port(F, 'Loading file from', (24, 356), (266, 296), (10, 175), (208, 374)); warn(F, 3, [326, 356, 386])
block(F, 0, 431, [456, 485], 'An error occurred while loading|the file. Please choose a file again.')
F = 'FILE08C4'
port(F, 'Saving file to', (26, 358), (25, 54), (23, 188), (222, 362)); warn(F, 3, [84, 114, 144]); short(F, 73, 405, 'file', (172, 201), (4, 171), (259, 473), 60, 0, [231, 261])
port(F, 'Loading system file from', (2, 430), (290, 321), (45, 210), (246, 410)); warn(F, 38, [350, 380, 410])
block(F, 12, 227, [441, 471], 'The file was|saved successfully.'); block(F, 238, 453, [441, 471], 'The file was|loaded successfully.')
F = 'FILE09C4'
port(F, 'Saving system file to', (2, 430), (24, 54), (45, 210), (244, 384), '- is it all right'); block(F, 48, 378, [84], 'to overwrite the old file?')
block(F, 0, 476, [115, 144], 'The memory card to copy from has|been removed. Please start again.'); block(F, 0, 355, [176, 206, 236], 'Removing or inserting memory|cards interrupts the work.|Please start again.')
guide('FILE10', 18, 41, None, 64)
for b, t in zip((22, 50, 78, 106, 133), ('Go back', 'Close menu', 'Delete save file', 'Copy save file', 'Close menu')): small('FILE_SUBC', 5, 164, b, t)
for k, t in enumerate(('Delete', "Don't delete", 'Overwrite', "Don't overwrite")): button('FILE04', 70, 24 + 96 * k, t, 56)
for k, t in enumerate(('Yes', 'No')): button('FILE04', 206, 229 + 96 * k, t, 46)

# --- button guide, lists of mail ---------------------------------------------------------------------------------------------
F = 'GUIDE'
def rows(L): [small(F, x0, x1, b, t, icon=True) for x0, x1, b, t in L]
rows([(58, 322, 62, SUB), (26, 293, 84, SUB), (26, 293, 106, SUB), (27, 104, 129, 'Choose'), (135, 259, 129, 'Confirm'), (26, 293, 152, 'Cancel'), (27, 104, 175, 'Choose'), (135, 259, 175, 'Confirm'), (26, 302, 198, BACK)])
rows([(26, 88, 221, 'Choose'), (26, 149, 244, 'Confirm'), (26, 293, 267, 'Cancel'), (26, 88, 289, 'Choose'), (26, 149, 312, 'Confirm'), (26, 302, 335, BACK), (26, 88, 357, 'Choose'), (26, 149, 381, 'Confirm')])
for x, b in ((44, 402), (30, 421), (30, 441)): small(F, x, 267 if x == 44 else 253, b, SUB, z=16, icon=True)
F = 'INDEX02'
small(F, 3, 217, [20, 42], 'Please choose the mail|to download.'); guide(F, 64, 87, 109, x=(28, 26, 28)); small(F, 3, 217, 132, 'Please press any button.'); small(F, 420, 501, 248, 'Received', icon=True); small(F, 440, 500, 270, 'Total', icon=True)
block(F, 1, 355, [159, 187, 215], 'The chosen mail will be|deleted from the server.|Really delete it?', kind='p'); block(F, 2, 332, [243, 269], 'Some mail is selected.|Receive its contents?', kind='p')
block(F, 1, 452, [297, 325, 355, 384], 'No more mail can be downloaded|at one time. Once you have read|some mail, delete it, and you can|download new mail again.', kind='p')
block(F, 3, 500, [411, 439, 469, 498], 'Only 100 pieces of new mail can be|downloaded at a time. More is still on|the server. To download the rest,|please delete mail from the server.', kind='p')
for k, (t, b) in enumerate((('Yes', 22), ('No', 54))):
    for i in range(3): r = 451 - 46, b + 64 * i - 19, 451 + 46, b + 64 * i + 2; add('INDEX01', clean(r), lambda im, b=b + 64 * i, t=t, i=i: letters(im, 451, b - 2, t, 18, WHITE if i == 2 else BLACK, align='c'))
for t, b in (('Receive', 215), ("Don't receive", 247)):
    for i in range(3): r = 451 - 46, b + 64 * i - 19, 451 + 46, b + 64 * i + 2; add('INDEX01', clean(r), lambda im, b=b + 64 * i, t=t, i=i: letters(im, 451, b - 2, t, 18, WHITE if i == 2 else BLACK, f=squeeze([t], R, 18, 92), align='c'))


def head(f, r, t, z=19):
    """white heading of a column on its small plate"""
    add(f, cover((r[0] - 1, r[1] - 2, r[2] + 1, r[3] + 1)), lambda im: letters(im, r[0] + 1.5, r[3] - 5, t, z, WHITE, C, f=squeeze([t], C, z, r[2] - r[0] - 3), fat=.45))


head('INDEX01', (0, 191, 67, 212), 'From'); head('INDEX01', (70, 191, 114, 212), 'Subject'); head('INDEX01', (116, 191, 159, 212), 'Date')
for F in ('MR_BAG', 'MR_NEW', 'MR_SAVE'): head(F, (132, 191, 199, 212), 'To' if F == 'MR_BAG' else 'From'); head(F, (132, 215, 176, 236), 'Subject'); head(F, (178, 215, 221, 236), 'Date')
for F in ('MR_BAG', 'MR_NEW'): small(F, 201, 411, 117, 'Which mail will you read?'); guide(F, 138, 161, None, 185, x=(224, 222, 222), end=498)


def later(f, x, y):
    for r, t in (((38, 405, 72, 430), '/'), ((100, 407, 138, 430), ''), ((146, 378, 203, 397), 'points'), ((249, 378, 278, 397), 'min'), ((313, 377, 359, 397), 'sec')):
        add(f, clean(r), lambda im, r=r, t=t: t and letters(im, {'points': 202, 'sec': 356}.get(t, (r[0] + r[2]) / 2), r[3] - (6 if t == '/' else 4), t, 17, GREY, B, align='r' if t in ('points', 'sec') else 'c'))
    block(f, 1, 176, [461], 'Send Later', 'l', kind='p', z=23); small(f, 7, 155, [483, 503], 'The mail will be|saved for now.')
later('LATER01', 0, 0); later('MW_ME04', 0, 0)
F = 'LATER02'
for x0, x1, y, t in ((2, 215, [23, 54], 'Receiving new|mail contents...'), (1, 214, [81, 112], 'New mail contents|received.'), (4, 216, [139, 168], 'The mail will be|deleted from server.'), (4, 233, [195, 224], 'Deleting mail|from the server...'), (4, 241, [251, 280], 'The mail was deleted|from the server.'),
                     (1, 262, [307], 'Disconnecting from server.'), (1, 279, [333], 'Disconnecting...'), (2, 263, [359], 'The line was disconnected.'), (236, 425, [23, 53], 'The call will end.|Is that all right?')): block(F, x0, x1, y, t, kind='p')
block(F, 2, 312, [387, 418], 'Disconnected, as there was|no input for some time.'); small(F, 261, 331, 74, 'Hang up', icon=True); small(F, 237, 432, 98, 'the phone line'); small(F, 260, 312, 120, 'Choose', icon=True); small(F, 260, 402, 144, 'Confirm', icon=True)
guide(F, 440, 463, None, 487); small(F, 3, 217, 510, 'Please press any button.')
MENU = 'Close menu'
def menu(f, x, bottoms, texts, **k):
    for b, t in zip(bottoms, texts): small(f, x, x + 160, b, t, room=159, **k)
menu('MR_SUB', 6, (173, 200, 228, 256, 283, 311, 341, 369, 396, 424), ('Save', 'Delete', 'Reply', 'Add to address book', 'Back to list', MENU, 'Next screen', 'Erase all', 'Stop writing', MENU))
menu('MR_SUB', 179, (173, 200, 228, 256, 283, 312, 341, 368), ('Play', 'Pause', 'Stop', 'Change speed', MENU, 'Use pictograms', 'Open address book', 'Go back'))
menu('MW_SUB', 7, (173, 200, 228, 256, 283, 311, 340, 367, 396, 423, 452, 480, 508), ('Load mail', 'Save mail', 'Preview', 'Done', 'Erase all', 'Stop writing', 'Go back', MENU, 'Back to writing', 'Play', 'Pause', 'Stop', 'Change speed'))
menu('MW_SUB', 180, (173, 200, 228, 256, 284, 312, 339, 368, 397, 424, 452, 479, 508), ('Change letter paper', 'Use signature', 'Use pictograms', 'Use sample text', 'Use stamp', 'Add sound', 'Add BGM', 'Open address book', 'Add to address book', 'Register', 'Delete', 'Confirm', 'Cancel'))
menu('MW_TI02', 128, (326, 353, 381, 409, 437, 465, 493), ('Next screen', 'Erase all', 'Stop writing', MENU, 'Open address book', 'Add to address book', 'Use pictograms'))
menu('MW_ORI_MSG', 7, (227, 256, 283, 311, 340, 369, 396), ('Done', 'Erase all', 'Stop writing', MENU, 'Open address book', 'Add to address book', 'Use pictograms'), font=B, fill=GREY, z=17)
for b, t in zip((30, 67, 106, 145, 181, 220, 258, 298, 334, 372, 410, 448), ('Fireworks', 'Wind chime', "Santa's reindeer bells", "New Year's Day", 'Christmas', "New Year's Eve temple bell", 'Bamboo water clapper', 'Festival music', 'Temple', 'Church bells', 'Bon Festival 1', 'Bon Festival 2')):
    block('MSE_SEA1', 4, 340, [b], t, 'l', kind='p', font=B, fill=NIGHT)

# --- writing -----------------------------------------------------------------------------------------------------------------
F = 'MW_ME01'
for x0, x1, y, t in ((201, 507, [25], 'Really stop writing?'), (229, 487, [55], 'Really erase it all?'), (338, 494, [85], 'What will you do?'), (286, 500, [116, 146], 'No original text|has been registered.'), (311, 473, [175], 'Register one?'), (336, 498, [205], 'Send it?')): block(F, x0, x1, y, t)
for cx, b, t, h in ((63, 229, 'Stop', 46), (187, 229, "Don't erase", 46), (63, 325, "Don't stop", 46), (187, 325, 'Register', 46), (309, 325, 'Yes', 46), (442, 325, 'Send', 57), (61, 421, 'Erase', 46), (184, 421, 'Use', 46), (309, 421, 'No', 46), (442, 421, 'Send later', 57)): button(F, cx, b, t, h)
F = 'MW_TI01'
for cx, b, t in ((317, 122, 'Stop'), (443, 122, "Don't erase"), (317, 218, "Don't stop"), (441, 218, 'Erase')): button(F, cx, b, t, 46)
block(F, 229, 498, [338], 'Really erase it all?'); block(F, 195, 501, [366], 'Really stop writing?')
for F in ('MW_TI01', 'MW_ORI', 'MW_SIGN'):          # month and day, hour and minute: 12 / 24, 10 : 30
    for r, t in (((371, 9, 401, 28), '/'), ((434, 12, 466, 28), ''), ((386, 35, 401, 52), ':'), ((434, 35, 466, 51), ''), ((409, 58, 466, 75), 'points')):
        add(F, clean(r), lambda im, r=r, t=t: t and letters(im, 465 if t == 'points' else 393, r[3] - 3 - (t == 'points'), t, 17, GREY, B, align='r' if t == 'points' else 'c'))
F = 'MW_TI01'
add(F, cover((30, 390, 130, 434), WHITE), lambda im: letters(im, 79, 421, 'Flower Division', 22, ((255, 170, 190), (245, 60, 110)), S, (60, 40, 45), 1.2, squeeze(['Flower Division'], S, 22, 148, 1.2), 'c'))
add(F, cover((168, 390, 278, 434), WHITE), lambda im: letters(im, 223, 421, 'Normal', 27, (187, 170, 238), S, (40, 30, 60), 1.2, 1, 'c'))
def green_mail(im):
    L = Image.new('RGBA', im.size, (120, 215, 90, 0)); letters(L, 342, 422, 'Mail', 30, (120, 215, 90), K, (120, 215, 90), 1.5, 1, 'c'); im.alpha_composite(L.filter(ImageFilter.GaussianBlur(1.2))); letters(im, 342, 422, 'Mail', 30, BLACK, K, align='c')
add(F, cover((288, 390, 396, 434), WHITE), green_mail)
head(F, (401, 397, 445, 418), 'Subject'); head(F, (401, 421, 465, 442), 'To')
F = 'MW_ME03'
block(F, 2, 358, [402, 436], 'The mail address is wrong.|Please enter it again.')
for r, t, cx in (((38, 5, 160, 28), 'Group', 99), ((228, 5, 325, 27), 'Comment', 277), ((36, 189, 133, 212), 'Address', 84)): add(F, clean(r), lambda im, t=t, cx=cx, r=r: letters(im, cx, r[3] - 5, t, 22, WHITE, B, align='c'))
block('MW_ME06', 3, 271, [25], 'Added to the address book.'); block('MW_ME06', 3, 295, [55, 91, 126], 'The address book is full.|No more addresses|can be added.')
add('MW_ME05', clean((195, 50, 365, 91)), lambda im: letters(im, 280, 77, 'Pictogram List', 23, WHITE, R, align='c', f=squeeze(['Pictogram List'], R, 23, 166), shadow=(2, 2, (0, 68, 153)), fat=.4))


def pill(f, r, t):
    """letters in pink circles -> one word on a pink bar"""
    def draw(im):
        L = Image.new('RGBA', ((r[2] - r[0]) * Q, (r[3] - r[1]) * Q), WHITE + (255,)); ImageDraw.Draw(L).rounded_rectangle((0, 0, L.width - 1, L.height - 1), L.height // 2, (255, 136, 187)); im.paste(L.resize((r[2] - r[0], r[3] - r[1]), Image.LANCZOS), r[:2])
        letters(im, (r[0] + r[2]) / 2, r[3] - 10, t, 24, WHITE, R, f=squeeze([t], R, 24, r[2] - r[0] - 14), align='c', shadow=(1, 1, (190, 90, 135)), fat=.4)
    add(f, lambda im: None, draw)
pill('MW_ORI', (192, 98, 388, 134), 'Original'); pill('MW_SIGN', (192, 98, 308, 134), 'Signature'); head('MW_ORI', (97, 197, 143, 220), 'Text', 20)
F = 'MW_ORI_MSG'
for cx, b, t in ((253, 24, 'Stop'), (379, 24, "Don't erase"), (253, 120, "Don't stop"), (377, 120, 'Erase')):
    for i in range(3): r = cx - 48, b + 32 * i - 18, cx + 48, b + 32 * i + 2; add(F, clean(r), lambda im, cx=cx, b=b + 32 * i, i=i, t=t: letters(im, cx, b - 3, t, 18, (51, 102, 170) if i else WHITE, B, f=squeeze([t], B, 18, 94), align='c'))
for x0, x1, b, t in ((196, 477, 217, 'Really erase it all?'), (195, 502, 247, 'Really stop writing?')): block(F, x0, x1, [b], t, font=B, fill=(238, 17, 85))


# --- pictures with something behind the letters --------------------------------------------------------------------------------
def fill_in(im, r, hit, grow=1):
    a = im.getchannel('A'); G.inpaint(im, r, hit, grow); im.putalpha(a)


def petals(cx, cy, R, rot, grow=0, k=1):
    """outline of a cherry blossom of radius R, one petal pointing rot degrees from the top"""
    o = []
    for i in range(360):
        p = abs((i + 36) % 72 - 36); r = R * (1 - .5 * (p / 36) ** 3.2) - R * .16 * max(0, 1 - p / 8) + grow; q = np.radians(i + rot); o.append(((cx + r * np.sin(q)) * k, (cy - r * np.cos(q)) * k))
    return o


def blossoms(size, back, pink, at, R=17, k=8):
    """back (RGB array) with blossoms at (x, y, angle)"""
    im = Image.fromarray(back.astype(np.uint8)).resize((size[0] * k, size[1] * k), 0); d = ImageDraw.Draw(im)
    for x, y, rot in at:
        d.polygon(petals(x, y, R, rot, 1.6, k), WHITE); d.polygon(petals(x, y, R, rot, -.2, k), pink)
        for i in range(5): q = np.radians(rot + 36 + 72 * i); d.line((x * k, y * k, (x + R * .7 * np.sin(q)) * k, (y - R * .7 * np.cos(q)) * k), WHITE, round(k * 1.5))
        d.ellipse([(x - 1.6) * k, (y - 1.6) * k, (x + 1.6) * k, (y + 1.6) * k], WHITE)
    return np.asarray(im.resize(size, Image.BOX))


def flowers(f, r, t, x, room, first, n, y, pink=(255, 187, 221)):
    """black brush letters on a row of blossoms, 34.1 dots apart in four positions: the row is drawn anew on its stripes"""
    def clear(im):
        c = np.asarray(im.crop(r).convert('RGB')); back = np.repeat(c[:, :1], c.shape[1], 1)          # the stripes, from the column before the first blossom
        if f == 'MW_ME03': back[:] = im.getpixel((241, 473))[:3]; back[482 - r[1]:502 - r[1]] = im.getpixel((333, 492))[:3]
        im.paste(Image.fromarray(blossoms((r[2] - r[0], r[3] - r[1]), back, pink, [(first + 34.1 * i + .5 - r[0], y + .5 - r[1], (0, 18, 48, 24)[i % 4]) for i in range(n)])).convert('RGBA'), r[:2])
    add(f, clear, lambda im: letters(im, x, y + 9, t, 29, (34, 34, 34), K, f=min(1.25, room / width(t, K, 29)), align='c'))
flowers('INDEX01', (14, 458, 432, 498), 'Newly Arrived Mail', 222, 340, 35, 12, 478, (255, 204, 221)); flowers('MR_NEW', (44, 466, 462, 506), 'Newly Arrived Mail', 252, 340, 65, 12, 486); flowers('MR_BAG', (78, 466, 426, 506), 'Unfinished Mail', 251, 255, 97, 10, 486)
flowers('MR_SAVE', (42, 466, 426, 506), 'Saved Mail', 234, 300, 63, 11, 486); flowers('MW_ME03', (230, 472, 439, 512), 'Address Book', 332, 160, 249.5, 6, 491)


def keys(im, r, src):
    """the row of dots above the letters repeated downward (the plates have a fine pattern of columns)"""
    im.paste(im.crop((r[0], src, r[2], src + 1)).resize((r[2] - r[0], r[3] - r[1]), 0), r[:2])
def key(f, r, t, fill, z=15, font=C, fat=.45): add(f, (lambda im: keys(im, r, r[1])) if fill == WHITE else clean(r, WHITE + (255,)), lambda im: letters(im, (r[0] + r[2]) / 2, r[3] - 7, t, z, fill, font, f=squeeze([t], font, z, r[2] - r[0], .7), align='c', fat=fat))
MODES = 'full', 'half', 'kana', 'KATA', 'abc', 'ABC'; PURPLE = 221, 131, 238
for i, t in enumerate(MODES): key('KEY_OFF', (66 + 32 * i, 451, 93 + 32 * i, 476), t, WHITE); key('KEY_ON', (99 + 32 * i, 420, 123 + 32 * i, 444), t, PURPLE)
key('KEY_OFF', (110, 419, 272, 444), 'convert / space', WHITE, 18, B, 0); key('KEY_ON', (76, 451, 246, 476), 'convert / space', PURPLE, 18, B, 0)
for f, c in ('KEY_OFF', WHITE), ('KEY_ON', PURPLE):          # sideways in the Japanese game too
    r = 453, 429, 505, 501; add(f, (lambda im, r=r: keys(im, r, r[1])) if c == WHITE else clean(r, WHITE + (255,)), lambda im, c=c: [letters(im, 479, y, t, 18, c, B, f=squeeze(['enter', 'return'], B, 18, 50), align='c') for t, y in (('enter', 461), ('return', 483))])


def chip(cell, oval, t, back, ink):
    def draw(im):
        w, h = cell[2] - cell[0], cell[3] - cell[1]; L = Image.new('RGBA', (w * Q, h * Q), WHITE + (255,)); ImageDraw.Draw(L).ellipse([(v - cell[i % 2]) * Q for i, v in enumerate(oval)], back); im.paste(L.resize((w, h), Image.LANCZOS), cell[:2])
        letters(im, (oval[0] + oval[2]) / 2, round(oval[3]) - 1, t, 15, ink, B, f=squeeze([t], B, 15, w - 4), align='c')
    add('KEY_EX', lambda im: None, draw)
P, N, U = ((255, 204, 221), (238, 0, 85)), ((170, 255, 238), (0, 119, 68)), ((102, 221, 255), (0, 51, 204))
for c, o, t, k in (((0, 30, 48, 48), (0, 33, 46, 45), 'Full', P), ((50, 30, 98, 48), (50, 33, 96, 45), 'Half', P), ((0, 50, 72, 68), (1, 53, 71, 65), 'Hiragana', N), ((74, 50, 146, 68), (75, 53, 145, 65), 'Katakana', N), ((148, 50, 220, 68), (149, 53, 219, 65), 'ABC 123', N), ((0, 70, 90, 88), (1, 74, 89, 86), 'Romaji', U), ((92, 70, 182, 88), (93, 74, 181, 86), 'Kana', U)): chip(c, o, t, *k)
add('KEY_EX', clean((20, 94, 242, 121)), lambda im: letters(im, 130, 115, 'Now Loading', 27, WHITE, K, align='c'))


DOC = [(1, (89, 44), (184, 44), (223, 83), (223, 197), (89, 197)), (0, 183, 40, 183, 83, 4), (0, 183, 83, 226, 83, 4)]          # brown sheet with a folded corner, scale 316 / 160
def ruled(ys, x=110, c=0): return [(c, x, y, 203, y, 4) for y in ys]
ICONS = {          # drawings of the cards: (1 brown / 0 paper, points of a shape) or (.., x, y, x2, y2, width of a line), last: 'dots' in the scale given first
    ('MENU_SEL01', 0): (5, [(1, (210, 230), (212, 180), (250, 122), (290, 114), (520, 114), (560, 125), (583, 180), (585, 230), (490, 230), (490, 185), (305, 185), (305, 230)), (1, (315, 195), (345, 195), (345, 222), (450, 222), (450, 195), (480, 195), (480, 235), (555, 320), (555, 465), (540, 480), (255, 480), (240, 465), (240, 320), (315, 235))]
                            + [(0, (x, y), (x + 30, y), (x + 30, y + 27), (x, y + 27)) for x in (315, 360, 405, 450) for y in (300, 345, 390)]),
    ('MENU_SEL01', 1): (5, [(1, 165, 170, 165, 460, 10), (1, 635, 170, 635, 460, 10), (1, 160, 175, 200, 175, 10), (1, 600, 175, 640, 175, 10), (1, (190, 145), (300, 150), (395, 188), (395, 460), (300, 425), (190, 418)), (1, (405, 188), (500, 150), (610, 145), (610, 418), (500, 425), (405, 460))]),
    ('MENU_SEL01', 2): (3, [(1, (195, 48), (240, 48), (340, 78), (358, 100), (362, 140), (387, 240), (155, 304), (120, 175), (135, 148)), (0, 122, 178, 202, 205, 4), (0, 202, 205, 290, 182, 4), (0, 290, 182, 332, 150, 4), (0, 290, 182, 387, 240, 4), (0, 202, 205, 155, 302, 4)]),
    ('MENU_SEL01', 3): (3, [(1, (155, 95), (325, 95), (325, 270), (270, 290), (215, 290), (155, 272)), (0, (188, 118), (292, 118), (292, 200), (188, 200)), (0, 183, 245, 213, 245, 9), (0, 198, 230, 198, 260, 9), (0, 262, 245, 272, 245, 10), (0, 292, 238, 302, 238, 10)]),
    ('MENU_SEL01', 4): (3, [(1, (205, 74), (220, 64), (262, 64), (278, 74), (288, 92), (285, 115), (272, 145), (270, 208), (210, 208), (208, 145), (195, 115), (192, 92)), (1, (150, 214), (330, 214), (330, 288), (150, 288))]),
    ('MENU_SEL01', 5): (3, [(1, (145, 48), (342, 48), (342, 290), (145, 290)), (0, 157, 55, 157, 288, 6), (0, 329, 55, 329, 288, 6), (0, 157, 58, 329, 58, 6), (0, 157, 285, 329, 285, 6), (0, 307, 182, 311, 182, 16)]),
    ('MENU_SEL01', 6): (3, [(1, (87, 72), (390, 72), (390, 287), (87, 287)), (0, (153, 98), (320, 98), (320, 263), (153, 263))] + [(1, 175, y, 300, y, 3) for y in (130, 147, 164, 181, 198, 216, 234)]),
    ('MENU_SEL02', 0): (1.975, [(1, (85, 192), (85, 140), (181, 40), (226, 90), (138, 192)), (0, (90, 148), (130, 188), (98, 188), (90, 180)), (0, 110, 146, 190, 60, 4), (0, 130, 168, 212, 80, 4)]),
    ('MENU_SEL02', 2): (1.975, DOC + ruled((73, 93, 112, 132, 152, 172))),
    ('MENU_SEL02', 4): (1.975, [(1, (83, 81), (187, 29), (250, 155), (148, 207)), (0, (112, 92), (182, 64), (196, 92), (126, 124))]),
    ('MENU_SEL03', 0): (1.975, [(1, *petals(158, 118, 84, 0)), (0, *petals(158, 118, 74, 0)), (1, *petals(158, 118, 68, 0))] + [(0, 158, 118, 158 + 44 * np.sin(np.radians(q)), 118 - 44 * np.cos(np.radians(q)), 4) for q in range(36, 396, 72)]),
    ('MENU_SEL03', 2): (1.975, [(1, (73, 85), (228, 45), (252, 142), (92, 182)), (0, 73, 88, 176, 122, 4), (0, 176, 122, 228, 48, 4), (0, 92, 180, 150, 114, 4), (0, 250, 142, 192, 104, 4)]),
    ('MENU_SEL04', 0): (1.975, [DOC[0], (0, (184, 46), (184, 83), (221, 83))] + ruled((73, 93, 112, 132, 152, 172))),
    ('MENU_SEL04', 2): (1.975, DOC + ruled((73, 93, 132, 172)) + [(0, x, y, x + 5, y, 4) for y in (112, 152) for x in range(110, 203, 9)]),
    ('MENU_SEL04', 4): (1.975, [(1, x, y, X, Y, 4) for x, y, X, Y in ((91, 45, 183, 45), (183, 45, 221, 83), (221, 83, 221, 195), (221, 195, 91, 195), (91, 195, 91, 45), (183, 45, 183, 83), (183, 83, 221, 83))] + ruled((73, 93, 113, 133, 153, 173), 112, 1))}


def card(f, i, t):
    """menu card: under the old letters paper and brown drawing are drawn anew, then English brush letters"""
    x, y = i % 2 * 162, i // 2 * 122; r = x + 7, y + 10, x + 153, y + 110; brown, paper = (150, 137, 118), (240, 238, 237)
    def clear(im):
        a = np.asarray(im.crop(r).convert('RGB')).astype(int); dark = a.max(2) < 100; h, w = dark.shape; free = np.zeros((h, w), bool); free[[0, -1]] = ~dark[[0, -1]]
        while True:          # what the outlines enclose belongs to the letters
            n = free.copy(); n[1:] |= free[:-1]; n[:-1] |= free[1:]; n[:, 1:] |= free[:, :-1]; n[:, :-1] |= free[:, 1:]; n &= ~dark
            if (n == free).all(): break
            free = n
        m = np.asarray(Image.fromarray(np.uint8(~free) * 255).filter(ImageFilter.MaxFilter(5))) > 0
        k, L = ICONS[f, i]; D = Image.new('L', (160 * 8, 120 * 8), 255); d = ImageDraw.Draw(D); z = 8 / k
        for c, *p in L:
            if isinstance(p[0], tuple): d.polygon([(u * z, v * z) for u, v in p], 255 * (1 - c))
            else: d.line([v * z for v in p[:4]], 255 * (1 - c), round(p[4] * z))
        s = np.asarray(D.resize((160, 120), Image.BOX).crop((7, 10, 153, 110)))[..., None] / 255
        grain = a - np.where((a.mean(2) < 190)[..., None], brown, paper); ok = ~m & (abs(grain).max(2) < 14); G_ = grain[ok]; noise = G_[np.random.default_rng(1).integers(0, len(G_), (h, w))]
        new = np.clip(np.array(brown) * (1 - s) + np.array(paper) * s + noise, 0, 255); im.paste(Image.fromarray(np.where(m[..., None], new, a).astype(np.uint8)).convert('RGBA'), r[:2])
    def draw(im):
        L = t.split('|'); q = squeeze(L, K, 28, 136, 2.2, .7)
        for j, l in enumerate(L): letters(im, x + 80, y + (69 if len(L) == 1 else 52 + 37 * j), l, 28, WHITE, K, (16, 20, 18), 2.2, q, 'c')
    add(f, clear, draw)
for f, cards in (('MENU_SEL01', ('Send & Receive', 'View Album', 'Read &|Write Mail', 'Memory Card|Data', 'View Stamps', 'Quit', 'Letter Paper')), ('MENU_SEL02', ('Write Mail', None, 'Read Mail', None, 'Address Book')),
                 ('MENU_SEL03', ('Write Flower|Division Mail', None, 'Write|Normal Mail')), ('MENU_SEL04', ('Read|New Mail', None, 'Read|Unfinished Mail', None, 'Read|Saved Mail'))):
    for i, t in enumerate(cards):
        if t: card(f, i, t)


def title_clear(im):
    """the letters are the spots of the wrong colour that don't touch the frame of their field"""
    a = np.asarray(im.convert('RGB')).astype(int)
    for hit, seeds, r in ((a[..., 1] < 165, ((234, 100),), (74, 125, 438, 226)), ((a[..., 1] > 70) | (a.max(-1) < 75), ((10, 100), (60, 100), (150, 88), (362, 88), (150, 300), (365, 300), (256, 135)), (160, 84, 352, 122)), ((a[..., 1] > 70) | (a.max(-1) < 75), ((10, 100), (60, 100), (150, 88), (362, 88), (150, 300), (365, 300), (256, 135)), (165, 250, 350, 300))):
        m = Image.fromarray(np.uint8(hit) * 255).copy()
        for q in seeds: ImageDraw.floodfill(m, q, 100)
        m = np.asarray(m.crop(r)) == 255; low = np.array(im.crop(r)); low[m] = 255, 0, 255, 255; P = Image.fromarray(low); fill_in(P, (0, 0, P.width, P.height), lambda p: (p[..., 1] < 10) & (p[..., 0] > 250) & (p[..., 2] > 250), 2); im.paste(P, r[:2])
def title(im):
    ink, edge = (225, 215, 20), (45, 0, 8)
    for i, c in enumerate('SAKURA WARS'):
        d = (i - 5) * 17; g = Image.new('RGBA', (120, 120), ink + (0,)); letters(g, 60, 67, c, 19, ink, R, align='c', shadow=(1, 1, edge)); g = g.rotate(-d * .17, Image.BICUBIC); over(im, g, 256 + d - 60, round(99 + (d / 82) ** 2 * 9) - 60)
    letters(im, 256, 281, 'Flower Division Mail', 21, ink, R, f=squeeze(['Flower Division Mail'], R, 21, 178), align='c', shadow=(1, 1, edge))
    f = 340 / width('KINEMATRON', S, 48); at = dict(font=S, f=f, align='c', tall=1.3)
    letters(im, 257, 198, 'KINEMATRON', 48, (60, 0, 10), **at); letters(im, 255, 196, 'KINEMATRON', 48, (225, 40, 40), **at); letters(im, 256, 197, 'KINEMATRON', 48, ((150, 0, 22), (130, 0, 18)), **at)
# M_TITLE00: tools/kn_art_title.py


# --- run ---------------------------------------------------------------------------------------------------------------------
def OUT(f):
    """what no piece of a picture contains (never seen)"""
    m = np.ones((512, 512), bool)
    for x, y, X, Y in PIECES[TEXTURE[f]] if f == 'FILE02AC4' else [(0, 0, 512, 512)]: m[y:Y, x:X] = False
    return m


def draw(f, a):
    im = Image.fromarray(a).copy(); lit = a[..., 3]
    if f in ('FILE02AC4', 'FILE03C4', 'FILE05C4', 'FILE06C4', 'FILE07C4', 'FILE08C4', 'FILE09C4', 'LATER02', 'MW_ME06'): b = a.copy(); b[lit <= 102] = 255, 255, 255, 0; b[OUT(f)] = 255, 255, 255, 0; im = Image.fromarray(b)          # a haze of 5 to 40% behind the letters, only noise
    for c, _ in T[f]: c(im)
    for _, d in T[f]: d(im)
    return np.asarray(im)


def pictures(read):
    out = {}
    for f in T:
        n = DIR + f + '.PVR'; d = bytearray(read(n)); (o, a), = og_adc.sheets(d); og_adc.encode(d, o, draw(f, a)); out[n] = bytes(d)
    return out


if __name__ == '__main__':
    from gdi import Gdi
    g = Gdi(ex.disc('kn')); os.makedirs(ex.ROOT + '/work/kns', exist_ok=True); new = pictures(g.read); D = {}
    for n, d in new.items():
        was = g.read(n); assert len(d) == len(was); a, b = (og_adc.sheets(x)[0][1] for x in (was, d)); f = n[len(DIR):-4]; D[f] = a, b; assert (a != b).any(), f
        if f in TEXTURE:
            m = np.zeros((560, 560), bool)
            for x, y, X, Y in PIECES[TEXTURE[f]]: m[y:Y, x:X] = True
            seen = (b[..., 3] > 102) & (abs(a.astype(int) - b).max(2) > (0 if was[25] == 1 else 60)) & ~m[:b.shape[0], :b.shape[1]]
            if seen.any(): print(f, 'OUTSIDE its pieces', [(int(y), int(x)) for y, x in np.argwhere(seen)[:4]], seen.sum())
        if was[25] == 1:          # pictures in blocks from a book of 256 change a little everywhere
            assert (a == b).all(2)[(draw(f, a) == a).all(2)].all(), f          # nothing else changed
            ys, xs = np.nonzero((a != b).any(2)); print(f, 'changed', xs.min(), ys.min(), xs.max(), ys.max())
        else:
            e = abs(a.astype(int) * (a[..., 3:] > 102) - draw(f, a).astype(int) * (a[..., 3:] > 102)).max(2) == 0; print(f, 'blocks: mean error where nothing was drawn %.1f' % abs(a.astype(int) - b)[e & (a[..., 3] > 102)].mean())
    L = list(D)
    for i in range(0, len(L), 2):
        s = Image.new('RGB', (1040, 1056), (90, 110, 140)); q = ImageDraw.Draw(s)
        for k, f in enumerate(L[i:i + 2]):
            q.text((0, k * 528), f, fill=(255, 255, 0))
            for j, a in enumerate(D[f]): p = Image.fromarray(a); s.paste(p, (j * 520, k * 528 + 13), p)
        s.save(ex.ROOT + '/work/kns/mail-%02d.png' % (i // 2))
    print(len(new), 'pictures')
