"""Kinematron: pictures of the connection screens, address book, letter paper and stamp boxes, desk, door menu and the verb pages.
pictures(read) -> {file name: new bytes}; CLI: check sheets work/kns/net-*.png (Japanese left, English right)
The program cuts its pieces by a table in 1ST_READ.BIN: 0x2047cc-0x2102d4, 24 bytes each: x, y, w, h, texture number, piece number (shorts). The rectangles below lie inside those pieces."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import og_adc
from sw3_gfx import B, R, ROOT, S
DIR, Z = 'LH_MAILER/IMAGE/', 4
BLACK, WHITE, GREY = (0, 0, 0), (255, 255, 255), (68, 68, 68)
BACK, SHUT = 'Go back to the previous screen', 'Close menu'


# --- drawing ----------------------------------------------------------------------------------------------------------------------
def width(t, font, size): return ImageFont.truetype(font, size * Z).getlength(t) / Z


def fit(L, w, font, size):
    """size and squeeze for lines L in w dots: a little smaller first, then narrower, then both"""
    for z, q in [(size - i, 1) for i in range(size // 9 + 1)] + [(size - size // 9 - i, .8) for i in range(size)]:
        if (m := max(width(t, font, z) for t in L)) * q <= w: return z, min(1, w / m)


def line(im, t, x, base, font, size, squeeze, ink, rim=0):
    """t from x on, on the baseline"""
    f = ImageFont.truetype(font, size * Z); w = int(f.getlength(t)) + 16 * Z
    for r, c in ((rim, WHITE), (0, ink)) if rim else ((0, ink),):
        m = Image.new('L', (w, 60 * Z)); ImageDraw.Draw(m).text((8 * Z, 40 * Z), t, 255, font=f, anchor='ls', stroke_width=round(r * Z)); m = m.resize((round(w / Z * squeeze), 60), Image.LANCZOS)
        L = Image.new('RGBA', im.size, c + (0,)); a = Image.new('L', im.size); a.paste(m.point(lambda v: v if v > 8 else 0), (round(x - 8 * squeeze), round(base) - 40)); L.putalpha(a); im.alpha_composite(L)


def seen(a): return np.dstack([a[..., :3] * (a[..., 3:] / 255), a[..., 3:]])


def erase(im, r, more=(0, 0)):
    """plate (or clear ground) of the rectangle r without its lettering -> (colour of the lettering, clear ground?). The dither of the ground has a period of 2; more = this many dots further on clear ground, for the outlines"""
    x0, y0, x1, y1 = r; a = np.array(im); p = a[y0:y1, x0:x1]; see = p[..., 3] < 128; clear = see.mean() > .15
    def most(q): u, n = np.unique(q.reshape(-1, 4), axis=0, return_counts=True); return u[n.argmax()]
    bg = most(p[see] if clear else p[~see]).astype(int); d = p[~see] if clear else p[(np.abs(p.astype(int) - bg)[..., :3].max(-1) > 60) & ~see]; ink = BLACK if clear or not len(d) else tuple(int(v) for v in most(d)[:3])
    if clear: x0, y0, x1, y1 = max(0, x0 - more[0]), max(0, y0 - more[1]), x1 + more[0], y1 + more[1]
    p = a[y0:y1, x0:x1].copy()
    for i in 0, 1:
        for j in 0, 1:
            q = p[i::2, j::2]; s = q[..., 3] < 128; hit = s if clear else ~s
            if hit.any(): q[np.ones_like(s) if clear else hit] = most(q[hit])
    a[y0:y1, x0:x1] = p; im.paste(Image.fromarray(a)); return ink, clear


def block(im, old, r, t, align='c', size=22, high=22, font=R, rows=None, ink=None):
    """the lettering in r (x0, y0, x1, y1) becomes t; first and last line stand where the Japanese ones (high dots) of the picture old stood; rows = (top, bottom) of the Japanese ink"""
    a = old.astype(int)[r[1]:r[3], r[0]:r[2]]; col, clear = erase(Image.fromarray(old), r); L = t.split('\n')
    if not t: return
    d = np.abs(a[..., :3] - col).max(-1) < 90; ys = np.flatnonzero((d & (a[..., 3] > 128)).any(1)); xs = np.flatnonzero((d & (a[..., 3] > 128)).any(0)); y0, y1 = rows or (r[1] + ys[0], r[1] + ys[-1] + 1); rim = 2 if clear else 0
    x = max(r[0] + xs[0], r[0] + rim + 1); w = r[2] - r[0] - 2 - 2 * rim if align == 'c' else r[2] - x - 1 - rim; z, q = fit(L, w, font, size); cap = -ImageFont.truetype(font, z * Z).getbbox('H', anchor='ls')[1] / Z
    a, b = (y0 + high / 2, y1 - high / 2) if len(L) > 1 else ((y0 + y1) / 2,) * 2
    low = ImageFont.truetype(font, z * Z).getbbox(L[-1], anchor='ls')[3] / Z; over = b + cap / 2 + low + rim + 1.2 - r[3]          # tails must stay inside the piece
    if over > 0: a, b = (a - over / 2 if len(L) > 1 else a - over), b - over
    a = max(a, r[1] + rim + cap / 2 + 1)
    was = np.array(im)
    for i, l in enumerate(L):
        c = a + (b - a) * i / max(1, len(L) - 1); line(im, l, (r[0] + r[2] - width(l, font, z) * q) / 2 if align == 'c' else x, c + cap / 2, font, z, q, ink or col, rim)
    now = np.array(im); lost = np.abs(seen(now) - seen(was)).max(-1); lost[r[1]:r[3], r[0]:r[2]] = 0; was[r[1]:r[3], r[0]:r[2]] = now[r[1]:r[3], r[0]:r[2]]; im.paste(Image.fromarray(was))
    if lost.max() > 90: print('cut', r, lost.max(), t)
    if q < .79: print('narrow', q, z, t)


# --- texts ------------------------------------------------------------------------------------------------------------------------
def help_(y, L, step=23, x=26, **k): return [((x, y + step * i, 306, y + step * i + 20), t, 'l', 17, 17) for i, t in enumerate(L)]


def buttons(x, y, L, half=52):
    """each in its normal, chosen and dark version"""
    return [((x - half, y + 32 * i + 6, x + half, y + 32 * i + 24), L[i // 3], 'c', 17, 17, R, (y + 32 * i + 7, y + 32 * i + 23)) for i in range(3 * len(L))]


ASK, LINE = 'Is this OK?', 'The line is busy.'
SEGA = 'If you use Sega Provider, please\ncheck “Billing Information”.'
T = {
    'ADD03': [((0, 0, 264, 84), 'Load the file for\nDream Passport.\n' + ASK), ((0, 86, 284, 170), 'Save as a file for\nDream Passport.\n' + ASK), ((0, 172, 210, 230), 'Do you really\nwant to delete it?'),
              ((0, 232, 232, 288), 'The address you\nchose was deleted.'), ((0, 290, 232, 346), 'The group you\nchose was deleted.'), ((0, 348, 308, 374), 'Added to the group.', 'l'), ((0, 376, 308, 402), 'Removed from the group.', 'l'),
              ((0, 404, 283, 432), 'Which do you register?', 'l'), ((0, 434, 283, 462), 'Which do you change?', 'l'), ((0, 464, 362, 492), 'Which contents do you delete?', 'l')]
             + [((316, 46 * i, 508, 46 * i + 44), t, 'l', 17, 17) for i, t in enumerate(('Choose an address\nto add.', 'Choose an address\nto remove.', 'Choose a group\nto delete.', 'Choose an address\nto change.', 'Choose a group\nto change.',
                                                                                       'Choose an address\nto delete.', 'Choose a group\nto save.', 'Choose an address\nto save.'))],
    'ADD04': [((24, y, 328, y + 20), 'trigger: open the submenu', 'l', 17, 17) for y in (0, 22)] + help_(58, ('Choose', 'Confirm', BACK)) + help_(218, ('Choose', 'Confirm', BACK))
             + [((0, 126, 328, 170), 'Choose the group you want\nto add an address to.', 'l', 17, 17), ((0, 172, 328, 216), 'Choose the group you want\nto remove an address from.', 'l', 17, 17), ((56, 286, 174, 307), 'triggers: open', 'l', 17, 17), ((0, 308, 174, 330), 'the submenu', 'l', 17, 17)]
             + buttons(436, 0, ('Load', 'Don’t Load', 'Address', 'Group', 'Delete'), 62) + buttons(284, 288, ('Don’t Delete',), 62) + buttons(174, 384, ('No',)) + buttons(298, 384, ('Yes',)),
    'ADD05': [((0, 0, 504, 94), 'Delete the address in the New entry group,\nor register the address from that group\nin a different group.'), ((0, 96, 476, 226), 'Delete the address in the DP group,\nor register the address\nfrom the DP group\nin a different group.'),
              ((0, 228, 286, 286), 'No more groups\ncan be registered.'), ((0, 288, 404, 348), 'A group with this name already\nexists. Please use another name.'), ((0, 350, 452, 442), 'The group you chose is full.\nNo more addresses can be\nadded to that group.'),
              ((0, 444, 364, 502), 'Load the address book data\nfrom the memory card?')],
    'ADD06': [((0, 0, 290, 64), 'The New entry group\ncannot be changed.'), ((0, 66, 290, 130), 'The New entry group\ncannot be deleted.'), ((0, 132, 360, 196), 'The mail address is wrong.\nPlease enter it again.')],
    'ADD_SUB': [((x, 150 + 28 * i, x + 168, 176 + 28 * i), t, 'l', 17, 17) for x, L in ((0, ('Load DP address book', 'Save as DP addresses', 'Load address book', 'Save address book', 'Go back', SHUT, 'Done', 'Erase all', 'Stop writing', SHUT)),
                                                                                      (173, ('Register', 'Change', 'Add to group', 'Remove from group', 'Erase', SHUT, 'Use pictograms'))) for i, t in enumerate(L)],
    'DOOR_SUB': [((x, 150 + 28 * i, x + 168, 176 + 28 * i), t, 'l', 17, 17) for x, L in ((0, ('Receive contents', 'Delete contents', 'Back to main menu', SHUT)), (173, ('Receive new mail', 'Choose all', 'Cancel all', SHUT))) for i, t in enumerate(L)],
    'BOOK01': [((66, 106, 385, 142), 'Letter Paper Collection', 'l', 29, 26)] + help_(148, ('Choose letter paper', 'Cancel'), x=23),
    'CHEST02': [((66, 76, 385, 108), 'Stamp Collection', 'l', 29, 26)] + help_(0, ('Choose a stamp', 'Cancel'), x=23),
    'DESK02': [((66, 106, 385, 140), 'Read & Write Mail', 'l', 29, 26)] + help_(148, ('Choose', 'Confirm', BACK), x=23),
    'DESK01': [(r, t, 'c', 29, 27, B) for r, t in (((12, 130, 164, 224), 'Write\nMail'), ((188, 130, 340, 224), 'Read\nMail'), ((12, 282, 164, 376), 'Address\nBook'), ((358, 6, 506, 98), 'Write\nMail'), ((358, 112, 506, 204), 'Read\nMail'),
                                                 ((358, 218, 506, 310), 'Address\nBook'), ((358, 324, 506, 416), 'Write\nMail'), ((196, 250, 344, 342), 'Read\nMail'), ((196, 356, 344, 448), 'Address\nBook'))],
    'CONN01': [((445, 76, 504, 99), 'points', 'l', 16, 16, B), ((317, 108, 349, 129), '/', 'c', 18, 16, B), ((380, 108, 414, 129), ''), ((342, 166, 450, 194), 'Login ID', 'l', 21, 20, B), ((342, 196, 450, 224), 'Password', 'l', 21, 20, B)]
              + [((362, y + 6, 444, y + 24), t, 'c', 17, 17, R, (y + 7, y + 23)) for y, t in zip(range(226, 390, 32), ('Yes', 'No') * 3)],
    'CONN04': [((0, 24, 274, 48), 'Dialing...', 'l'), ((0, 50, 256, 74), 'Connect to the server', 'l'), ((0, 76, 274, 100), 'Connecting to the server...', 'l'), ((0, 102, 282, 126), 'Connected to the server', 'l'), ((0, 128, 282, 184), 'Send the\nunfinished mail', 'l'),
               ((0, 186, 248, 210), 'Sending mail...', 'l'), ((0, 212, 256, 236), 'Mail sent', 'l'), ((0, 238, 284, 294), 'Receive the\nnew mail index'), ((0, 296, 284, 352), 'Receiving the\nnew mail index...'), ((0, 354, 284, 410), 'New mail index\nreceived'),
               ((0, 412, 306, 436), 'No new mail has arrived', 'l'), ((0, 439, 234, 495), 'Receive the contents\nof the new mail'), ((236, 438, 468, 466), 'Send the mail', 'l'),
               ((378, 133, 409, 153), 'min', 'l', 15, 15, B), ((442, 133, 490, 153), 'sec', 'l', 15, 15, B), ((284, 162, 392, 190), 'Mail Password', 'l', 17, 18, B), ((284, 192, 392, 220), 'Mail Account', 'l', 17, 18, B)],
    'CONN05': [((0, 0, 232, 56), 'Receiving the contents\nof the new mail...'), ((0, 58, 232, 114), 'Contents of the\nnew mail received'), ((0, 116, 230, 170), 'Delete the mail\nfrom the server'), ((0, 172, 238, 226), 'Deleting the mail\nfrom the server...'),
               ((0, 228, 256, 282), 'Mail deleted\nfrom the server'), ((0, 284, 282, 308), 'Disconnect from the server', 'l'), ((0, 310, 300, 334), 'Disconnecting...', 'l'), ((0, 336, 282, 360), 'Phone line disconnected', 'l'), ((0, 362, 346, 420), 'There was no input for a while,\nso the line was disconnected.'),
               ((0, 490, 284, 510), 'Press any button', 'l', 17, 17), ((234, 0, 440, 54), 'End the connection.\n' + ASK, 'l'), ((259, 56, 474, 77), 'Disconnect', 'l', 17, 17), ((234, 79, 474, 100), 'the phone line', 'l', 17, 17)]
              + help_(422, ('Choose', 'Confirm', BACK)) + [((259, 102, 430, 123), 'Choose', 'l', 17, 17), ((259, 125, 430, 146), 'Confirm', 'l', 17, 17)],
    'CONN06': [((0, 0, 512, 110), 'The phone line will be used to connect to the network. During the\nconnection you pay communication fees (phone call + provider).\nWith Isao.net, numbers that begin with 0990 are billed through\nDial Q2: a connection fee of 10 yen per 3 minutes is added\nto the price of the phone call.\n'
                'Do you want to connect to the network?', 'l', 16, 16)]
              + [((0, y, w, Y), t) for y, Y, w, t in ((120, 176, 435, 'No modem was found. Please check\nthat the modem is attached.'), (177, 234, 292, LINE + '\nCalling the next number.'), (235, 293, 341, LINE + '\nPlease wait for a while.'), (294, 380, 364, LINE + '\nPlease check whether the\nmodem settings are wrong.'),
                                                   (381, 499, 485, 'Could not dial. Please check\nwhether the modular cable is connected\nto the Dreamcast and whether\nthe modem settings are correct.'))],
    'CONN07': [((0, 1, 512, 89), 'The server does not respond. Please check the\nconnection settings. If they are correct, please\nask the DC Support Center or your provider.'), ((0, 89, 457, 204), 'Could not connect to the server.\nThe password may be wrong, or the server\nmay be busy. If you use Sega Provider,\nplease check your billing information.'),
               ((0, 206, 497, 293), 'The line is very busy and the call does not get\nthrough. Please check that the modem settings\nare correct, then try again in a while.'), ((0, 294, 509, 379), 'Could not connect to the server.\nThe login ID or password may be wrong, or the\nserver may be down for maintenance.'),
               ((0, 384, 363, 470), 'Your right of use has expired.\nPlease use Dorim to\nbuy a new one.')],
    'CONN08': [((0, 0, 456, 118), 'The mail password or the login password\nis not saved in the flash memory of the\nDreamcast. Please enter the password\nto connect to your provider.')],
    'CONN09': [((0, 38, 372, 132), 'Connection to the server failed.\n' + SEGA), ((0, 172, 360, 236), 'No password has been set.\nPlease enter the password.'), ((0, 276, 372, 370), 'The server does not answer.\n' + SEGA), ((0, 410, 382, 504), 'The phone number setting is not right.\nPlease check the phone number\nset in Dream Passport.')],
    'CONN10': [((0, 34, 490, 160), 'Could not connect to the server.\nPlease check your password and login ID.\n' + SEGA), ((0, 210, 512, 272), 'The line is very busy at the moment.\nPlease try again in a while.'), ((0, 308, 435, 367), 'The network settings of\nDream Passport have not been set up.'), ((0, 368, 435, 426), 'Please set up the network\nin Dream Passport.')],
    'CONN11': [((0, 48, 482, 110), 'The modular cable may be unplugged,\nor the phone line may be in use.'), ((0, 170, 314, 198), 'The other side disconnected.', 'l'), ((0, 249, 458, 310), 'This mail is bigger than the size limit\nand cannot be received.'), ((0, 361, 294, 422), 'The mail to receive was\nnot found on the server.')],
    'CONN12': [((0, 48, 316, 110), 'There was no input for a while.\nThe line will be disconnected.'), ((0, 187, 384, 250), 'The mail password is wrong.\nPlease enter it again.'), ((0, 290, 416, 378), 'The modem of the Dreamcast may be\nunplugged or have another problem.\nPlease check the modem.')],
}
for f, L in {'ADD01': [((386, 0, 502, 22), 'Group Name'), ((386, 24, 476, 46), 'Comment'), ((386, 48, 478, 70), 'Address')], 'ADD02': [((360, 68, 450, 88), 'Comment'), ((360, 90, 452, 112), 'Address'), ((360, 114, 448, 134), 'Group')]}.items(): T[f] = [(r, t, 'l', 20 if f == 'ADD01' else 18, 20, B, None, WHITE) for r, t in L]
T['ADD02'] += [((246, 78, 278, 96), '/', 'c', 18, 16, B), ((308, 78, 344, 96), ''), ((258, 104, 278, 122), ':', 'c', 18, 16, B), ((308, 104, 344, 122), ''), ((284, 130, 344, 148), 'points', 'l', 16, 16, B)]


def verbs():
    """the verb pages take their words from exe.tsv: 52 lines from 088da0 on"""
    W = [l.split('\t') for l in open(ROOT + '/text/kn/exe.tsv', encoding='utf8').read().split('\n') if '088da0' <= l[:6] <= '088f98' and l[6:7] == '\t']; assert len(W) == 52; out, k = {}, 0
    for c, n in zip(('A', 'KA', 'SA', 'TA', 'NA', 'HA', 'MA', 'YA', 'WA'), (12, 3, 6, 7, 7, 7, 5, 4, 1)):
        at = [(0, i) for i in range(9)] + [(128, i) for i in range(6, 9)] if c == 'A' else [(0, i) for i in range(n)]
        out[c + 'GYOU'] = [((x, 28 * i, x + (128 if c == 'A' and i > 5 else 170), 28 * i + 26), W[k + j][2], 'l', 21, 20, B, (28 * i + 3, 28 * i + 23)) for j, (x, i) in enumerate(at)]; k += n
    return out


# --- lettering on cherry blossoms, titles -----------------------------------------------------------------------------------------------
def centred(im, t, cx, base, font, size, w, ink, rim=0): z, q = fit([t], w, font, size); line(im, t, cx - width(t, font, z) * q / 2, base, font, z, q, ink, rim)


def marks(im):
    """group mark, name mark: every blossom gets the dots its Japanese letter hides from the other ones, 37 dots apart"""
    a = np.array(im); P = [(x, y, min(32, end - x)) for y, end in ((154, 352), (188, 314)) for x in range(96, end, 37)]; V = np.stack([np.pad(a[y:y + 32, x:x + w, :3].astype(float), ((0, 0), (0, 32 - w), (0, 0))) for x, y, w in P])
    pink, green = np.array((255, 187, 204)), np.array((170, 238, 153)); k = ((V - green) @ (pink - green) / ((pink - green) ** 2).sum()).clip(0, 1); free = np.abs(V - green - k[..., None] * (pink - green)).max(-1) < 14          # between pink and green: no letter here
    k = np.ma.median(np.ma.array(k, mask=~free), 0).filled(1)[..., None]; clean = (green + k * (pink - green)).round()          # under letters in every blossom: petal
    for x, y, w in P: a[y:y + 32, x:x + w, :3] = clean[:, :w]
    im.paste(Image.fromarray(a)); centred(im, 'Group Mark', 224, 179, B, 25, 240, (51, 51, 51)); centred(im, 'Name Mark', 205, 213, B, 25, 206, (51, 51, 51))


def address(im):
    """title: the left half of the first blossom is free of letters; mirrored it gives a whole one"""
    a = np.array(im); y = slice(192, 230); ground = np.repeat(a[y, :1], 202, 1).copy(); half = a[y, 0:20].copy(); part = np.concatenate([half, half[:, -2::-1]], 1); m = np.abs(part.astype(int) - ground[:, :1])[..., :3].max(-1) > 20
    for x in 0, 33, 66, 98, 131, 163: s = ground[:, x:x + 39]; s[m[:, :s.shape[1]]] = part[:, :s.shape[1]][m[:, :s.shape[1]]]
    a[y, 0:202] = ground; im.paste(Image.fromarray(a)); centred(im, 'Address Book', 101, 221, S, 32, 176, (34, 34, 34), 2)


def password(im):
    erase(im, (1, 99, 276, 133)); z, q = fit(['Enter Password'], 252, S, 34); L = Image.new('RGBA', im.size); x = 138 - width('Enter Password', S, z) * q / 2
    line(L, 'Enter Password', x + 4, 129, S, z, q, (170, 153, 102)); im.alpha_composite(L); line(im, 'Enter Password', x, 126, S, z, q, (17, 17, 17), 1.5)


MORE = 5, 2
OPS = {'ADD01': [address], 'ADD02': [marks], 'CONN01': [password]}
PLACE = {'ADD01': [(0, 190, 202, 232)], 'ADD02': [(96, 154, 352, 186), (96, 188, 314, 220)], 'CONN01': [(0, 98, 276, 134)]}


def pictures(read):
    out = {}
    for f, L in (T | verbs()).items():
        n = DIR + f + '.PVR'; d = bytearray(read(n)); t, old = og_adc.sheets(d)[0]; base = old.copy()
        if f == 'CONN04': p = base[128:184, :282]; p[p[..., 3] < 128] = 255          # its second line had a shorter plate than the English needs
        im = Image.fromarray(base).copy()
        for b in L: erase(im, b[0], MORE)
        for b in L: block(im, base, *b)
        for op in OPS.get(f, []): op(im)
        new = np.array(im); out_ = np.ones(old.shape[:2], bool)
        for x0, y0, x1, y1 in [(max(0, b[0][0] - MORE[0]), max(0, b[0][1] - MORE[1]), b[0][2] + MORE[0], b[0][3] + MORE[1]) for b in L] + PLACE.get(f, []): out_[y0:y1, x0:x1] = False
        assert (new[out_] == old[out_]).all(), (f, 'outside', np.argwhere((new != old).any(-1) & out_)[:5]); size = len(d); og_adc.encode(d, t, new); assert len(d) == size
        e = np.abs(seen(og_adc.sheets(d)[0][1]) - seen(old)).max(-1)[out_]          # code book pictures are packed anew: only a trace may change
        assert e.max(initial=0) == 0 if d[t + 9] != 3 else e.mean() < 1.5, (f, e.max(), e.mean()); out[n] = bytes(d)
    return out


if __name__ == '__main__':
    import ex; from gdi import Gdi
    g = Gdi(ex.disc('kn')); os.makedirs(ROOT + '/work/kns', exist_ok=True)
    for n, d in pictures(g.read).items():
        a, b = (Image.fromarray(og_adc.sheets(x)[0][1]) for x in (g.read(n), d)); s = Image.new('RGB', (a.width * 2 + 8, a.height), (90, 130, 110))
        s.paste(a, (0, 0), a); s.paste(b, (a.width + 8, 0), b); s.save('%s/work/kns/net-%s.png' % (ROOT, n[len(DIR):-4]))
