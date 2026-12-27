"""Sakura 2 text. The game draws a 32x32 cell per 16-bit unit and advances by the cell's ink width + 2, so a unit can be two English letters:
Pairs gives every letter pair in use the code of a kanji and paint() draws the pair into that kanji's cell. A line holds 20 units (sw2_exe) and 3 lines fit.
build(d, units, raw) -> SK*.CMP content with new lines."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c, sw1_font, sw2_exe
W = sw1_font.widths()
G = {}
NL, END = 0xfffe, 0xffff


def kanji():
    """(Shift-JIS code, cell) of the level-1 kanji, last first; the last cells of the sheet are used by sw2_exe"""
    out = []
    for j in range(0x3021, 0x4f54):
        r, c = j >> 8, j & 255
        if 0x21 <= c <= 0x7e:
            code = bytes((r | 0x80, c | 0x80)).decode('euc_jp').encode('cp932')
            out.append((code[0] << 8 | code[1], CELL0 + (r - 0x30) * 94 + c - 0x21))
    return [x for x in out if x[1] < sw2_exe.FREE_CELL][::-1]


CELL0 = 0x3021 - 0x2e35         # cell of the first kanji (constants at 0x12e4a of 1_SK2.BIN)


class Pairs:
    def __init__(self):
        self.free, self.code = kanji(), {}

    def units(self, line):
        """codes of one line of English"""
        out = []
        for p in split(line):
            if p not in self.code:
                self.code[p] = self.free.pop(0)
            out.append(self.code[p][0])
        return out

    def text(self, t):
        out = []
        for l in t.split('\n'):
            out += self.units(l) + [NL]
        return out[:-1] + [END]

    def paint(self, font):
        """font: unpacked FNT4B"""
        a = np.frombuffer(font, np.uint8)[4:].reshape(-1, 512).copy()
        for p, (_, cell) in self.code.items():
            y, x = cell // 32 * 32, cell % 32 * 16
            v = cell_image(p); a[y:y + 32, x:x + 16] = v[:, 0::2] << 4 | v[:, 1::2]
        return font[:4] + a.tobytes()


def cell_image(p):
    a = np.zeros((32, 32), np.uint8); x = 0
    for ch in p:
        if ch not in G:
            G[ch] = 15 - sw1_font.glyph(ch) if ch != ' ' else np.zeros((32, 32), np.uint8)
        w = min(32 - x, W[ch]); a[:, x:x + w] = np.maximum(a[:, x:x + w], G[ch][:, :w]); x += W[ch]
    # the game trims a cell to its ink: a dot of the lightest shade marks the edge of a blank
    if p[0] == ' ':
        a[31, 0] = max(a[31, 0], 1)
    if p[-1] == ' ':
        a[31, x - 3] = max(a[31, x - 3], 1)
    return SHADE[a]


# pixel value for a coverage of 0..15 (FNT4B.TPL): 0 blank, 15 black, 1..13 dark to light; 14 shows as mid grey in the dialogue box
SHADE = np.array([0, 13] + list(range(13, 0, -1)) + [15], np.uint8)


def advance(p, _c={}):
    if p not in _c:
        x = np.flatnonzero(cell_image(p).any(0)); _c[p] = int(min(32, x[-1] - max(x[0] - 1, 0) + 2))
    return _c[p]


def split(line):
    """letters of each unit"""
    out, i = [], 0
    while i < len(line):
        p = line[i:i + 2]
        if len(p) == 2 and W[p[0]] + W[p[1]] > 33:
            p = p[0]
        out.append(p); i += len(p)
    return out


def width(line):
    """pixels on screen"""
    return sum(map(advance, split(line)))


def parse(d):
    """Unpacked SK file -> (header, [unit list without the end mark])"""
    H = struct.unpack_from('<6I', d); n = struct.unpack_from('<I', d, H[2])[0]
    off = struct.unpack_from('<%dI' % (n - 1), d, H[2] + 4); w = struct.unpack_from('<%dH' % ((len(d) - H[3]) // 2), d, H[3])
    return H, [list(w[o:w.index(END, o)]) for o in off]


def jp(u):
    return ''.join('\n' if x == NL else struct.pack('>H', x).decode('cp932', 'replace') for x in u)


def build(d, units, raw):
    """d: unpacked SK file, units: unit list of every line -> packed file"""
    H, L = parse(d); body, off = [], []
    for u in units:
        off.append(len(body)); body += u + [END]
    n = len(off); assert n == len(L)
    head = bytearray(d[:H[3]]); struct.pack_into('<%dI' % n, head, H[2] + 4, *off)
    blob = struct.pack('<%dH' % len(body), *body); struct.pack_into('<I', head, 16, (len(head) + len(blob)) // 4 * 4 + 4)
    return s8c.pack(bytes(head) + blob, raw)


if __name__ == '__main__':       # self-check: keeping every line gives the original back
    for f in sys.argv[1:]:
        d = open(f, 'rb').read()
        if not s8c.head(d): continue
        assert s8c.unpack(build(s8c.unpack(d), parse(s8c.unpack(d))[1], d)) == s8c.unpack(d), f
    print('ok', len(sys.argv) - 1)
