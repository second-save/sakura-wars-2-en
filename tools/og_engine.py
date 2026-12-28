"""Oogami: English letters. Letter codes 0..95 (space, ASCII, note) in the font pages Mxx_0000/0001.PVR (256x256, 16 shades, 8x8 cells of 32), placed by their width; the program change for it; English messages -> MTB."""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import sw3_font, sw3_pic, og_text as T
from sw2_exe import sh4
BASE = 0x8c010000
CHARS = [chr(i) for i in range(32, 127)] + ['♪']; CODE = {c: i for i, c in enumerate(CHARS)}
TABLE = 0x8c10b954                      # widths: over error texts of the ADX library
CELL = 26                               # letters are drawn at the size of Sakura 3


def widths(): w = sw3_font.widths(); return [w[sw3_font.code(c)] if c != '♪' else sw3_font.glyph(c, CELL)[1] for c in CHARS]


def page(raw, n):
    """font page n (0 or 1) with the English letters; raw = the game's page"""
    im = np.zeros((256, 256), np.uint8)
    for i, c in enumerate(CHARS[n * 64:n * 64 + 64]):
        if c == ' ': continue
        y, x = i // 8 * 32, i % 8 * 32; g = sw3_font.glyph(c, CELL)[0]; im[y + 3:y + 3 + len(g), x:x + g.shape[1]] = g
    v = np.zeros(65536, np.uint8); v[sw3_pic.tw(256, 256).ravel()] = im.ravel(); return raw[:32] + (v[::2] | v[1::2] << 4).astype(np.uint8).tobytes() + raw[32 + 32768:]


# 8c0184f8: put one letter (r4 text object, r5 code, r6 colour) and move on by its width
PUT = """
mov #84,r3
add r4,r3
mov.w @(16,r4)=r0
mov r0,r7
shll2 r7
shll r7
add r3,r7               ; the next free letter: x, y, colour, page, u, v
add #1,r0
mov r0,r2
mov.w @(14,r4)=r0
cmp/gt r0,r2
bt full
mov r2,r0
full:
mov.w r0=@(16,r4)
mov #54,r0
mov.w.x @r4,r0
mov.w r0=@(2,r7)
mov #52,r0
mov.w.x @r4,r2
mov.w r2=@r7
mov r6,r0
mov.b r0=@(4,r7)
mov r5,r0
shlr2 r0
shlr2 r0
shlr2 r0
mov.b r0=@(5,r7)
mov r5,r0
shll2 r0                ; row (code / 8) * 32
and #0xe0,r0
mov.b r0=@(7,r7)
mov r5,r0
and #7,r0
shll2 r0
shll2 r0
shll r0
mov.b r0=@(6,r7)
mov.l table,r0
mov.b.x @r5,r1
mov #52,r0
sub r1,r2
mov.w.to r2,@r4
mov #64,r0
mov.w.x @r4,r2
add r1,r2
add #-1,r2              ; the caller adds 1: line length in dots instead of letters
rts
mov.w.to r2,@r4
table:
.long %d
"""
EXTRA = {'mov.w @(16,r4)=r0': 0x8548, 'mov.w @(14,r4)=r0': 0x8547, 'mov.w r0=@(16,r4)': 0x8148, 'mov.w r0=@(2,r7)': 0x8171, 'mov.w r2=@r7': 0x2721,
         **{'mov.b r0=@(%d,r7)' % n: 0x8070 | n for n in (4, 5, 6, 7)}, 'shlr2 r0': 0x4009}


def asm(s):
    for a, w in EXTRA.items(): s = s.replace(a, '.word %#x' % w)
    return sh4(s)


def rows(put):
    """contents of the script (Extras): fourteen rows 24 dots apart instead of columns 45 apart, all in view, chosen with Up and Down; the picture is og_art_album.script_menu"""
    h = bytes.fromhex
    put(0x8c023d8c, h('2de3'), h('18e3')); put(0x8c023d9e, h('3832'), h('3c32')); put(0x8c023e1e, h('e401'), h('7000')); put(0x8c023e30, h('00007043'), h('0000a043'))          # place of line i: 320, 112 + 24 i
    put(0x8c023d96, h('14e0'), h('18e0')); put(0x8c023da6, h('18e0'), h('14e0'))                                                                                                   # y and x change places
    put(0x8c0243a2, h('2de2'), h('18e2')); put(0x8c0243a8, h('14e0'), h('18e0')); put(0x8c0243ac, h('4833'), h('4c33')); put(0x8c024446, h('f001'), h('6400'))                     # the pen: y = 100 + 24 i ..
    put(0x8c0621bc, h('0000f84300003442'), h('000009440000c842'))                                                                                                # .. x = 548
    put(0x8c02438c, h('07e1'), h('7fe1')); put(0x8c0243de, h('0588'), h('0088'))                                                                                                   # never scrolls, no arrow
    put(0x8c0242f8, h('40c8'), h('20c8')); put(0x8c024334, h('80c8'), h('10c8'))                                                                                                   # Down, Up


def program(b):
    def put(a, old, new): o = a - BASE; assert b[o:o + len(old)] == old, hex(a); b[o:o + len(new)] = new
    rows(put)
    c = asm(PUT % TABLE)
    if len(c) > 120: raise ValueError(len(c))
    put(0x8c0184f8, bytes.fromhex('43635473'), c); w = widths(); assert max(w) < 128
    put(TABLE, b"E9040803:", bytes(w).ljust(128, b'\x20'))
    put(0x8c01831e, b'\xa6\x85', b'\x01\xe0')                                    # centred lines: length is in dots already
    put(0x8c025fde, b'\x0e\xe6', b'\x28\xe6')                                    # room for 40 letters in a name or answer (was 14)
    put(0x8c02b7c0, b'\x2a\xe6', b'\x78\xe6'); put(0x8c02b7d4, b'\x7e\x70', b'\x30\x70')     # room for 120 letters in a message (was 42)


def message(m, t):
    """original message, English lines (| = new line) -> bytes; the text takes as long as the Japanese and keeps its mouth movements"""
    C = list(T.codes(m)); speed, now, M = 8, 0, []
    for c in C:
        h = c[0]
        if h < 0x80: M.append((now, h >> 4)); now += speed
        elif 0xd0 <= h < 0xe0: speed = h & 15
        elif h == 0xf8: speed = c[1]
        elif h == 0xfa: now += c[1]
    last = max([i for i, c in enumerate(C) if c[0] < 0x80], default=-1); tail = [c for c in C[last + 1:] if c[0] > 0xf0 and c[0] != 0xfe and '{%s}' % c.hex() not in t]
    parts = re.findall(r'\{\w+\}|.', t); n = max(1, sum(len(p) == 1 and p != '|' for p in parts)); lo, more = divmod(now, n); o = b''.join(c for c in C[:1] if 0x80 <= c[0] < 0x90); k = was = 0
    if lo >= 15: lo, more = 15, 0
    for p in parts:
        if p == '|': o += b'\xfe'
        elif p[0] == '{' and len(p) > 1: o += bytes([0xc0 | int(p[2:-1])]) if p[1] == 'c' else bytes.fromhex(p[1:-1])
        else:
            s = lo + (k < more)
            if s != was: o += bytes([0xd0 | s]); was = s
            at = now * k / n; mouth = [q for x, q in M if x <= at][-1] if M else 1
            o += bytes([mouth << 4, CODE[p]]); k += 1
    return o + b''.join(tail)


def script(raw, E):
    """chapter file with English messages: E = {number: text with |}"""
    S = T.split(raw); n = len(S); S = [message(m, E[i]) if i in E else m for i, m in enumerate(S)]; o, at = b'', []
    for m in S: at.append(16 + 4 * n + len(o)); o += m
    return raw[:16] + struct.pack('<%dI' % n, *at) + o


if __name__ == '__main__':              # self-check: letters, program and a message
    import ex; from gdi import Gdi
    g = Gdi(ex.disc('og1')); b = bytearray(g.read('1ST_READ.BIN')); program(b); print('routine', len(asm(PUT % TABLE)), 'of 120')
    M, R, a = {}, {4: 0x1000, 5: 77, 6: 3, 15: 0}, 0x8c0184f8 - BASE         # run the routine for 'm' (row 1, column 5 of page 1): only what it stores matters
    M.update({0x1010: 2, 0x100e: 9, 0x1034: 100, 0x1036: 50, 0x1040: 7}); sx = lambda v, n: v - (1 << n) if v >> n - 1 & 1 else v; T_ = False; end = None
    while end != 0:
        w, = struct.unpack_from('<H', b, a); n, m, h, k = w >> 8 & 15, w >> 4 & 15, w >> 12, w & 15; i = w & 255; here = a; a += 2; end = None if end is None else end - 1
        if h == 14: R[n] = sx(i, 8)
        elif h == 7: R[n] += sx(i, 8)
        elif h == 9: R[n] = sx(struct.unpack_from('<h', b, here + 4 + 2 * i)[0], 16)
        elif h == 13: R[n], = struct.unpack_from('<I', b, (here & ~3) + 4 + 4 * i)
        elif h == 8 and n in (0, 1, 4, 5): at = R[m] + k * (1 + n % 4); (M.__setitem__(at, R[0]) if n < 4 else R.__setitem__(0, M[at]))
        elif h == 8 and n == 9: a += 2 + 2 * sx(i, 8) if T_ else 0
        elif h == 8 and n == 11: a += 0 if T_ else 2 + 2 * sx(i, 8)
        elif h == 12 and n == 9: R[0] &= i
        elif h == 3 and k in (12, 8, 7): (R.__setitem__(n, R[n] + R[m] * (1 if k == 12 else -1)) if k != 7 else None); T_ = R[n] > R[m] if k == 7 else T_
        elif h == 6 and k == 3: R[n] = R[m]
        elif h == 0 and k in (13, 12): R[n] = M[R[0] + R[m]] if k == 13 else b[R[0] + R[m] - BASE]
        elif h == 0 and k == 5: M[R[0] + R[n]] = R[m]
        elif h == 2 and k == 1: M[R[n]] = R[m]
        elif h == 4: R[n] = {0: R[n] << 1, 8: R[n] << 2, 9: R[n] >> 2}[i]
        elif w == 0xb: end = 1
        else: raise ValueError('%x: %04x' % (here + BASE, w))
    cell = 0x1054 + 16; assert [M[cell + i] & 255 for i in (0, 2, 4, 5, 6, 7)] == [100, 50, 3, 1, 5 * 32, 1 * 32], M
    assert (M[0x1010], M[0x1034], M[0x1040]) == (3, 100 - widths()[77], 6 + widths()[77]), M
    raw = g.read('M02.MTB'); G = CHARS; new = script(raw, {1: 'Everyone,|{c1}last night{c0} was rough.', 111: '...'}); S = T.split(new)
    assert T.read(S[1], G) == '{Ogami 3f}Everyone,|{c1}last night{c0} was rough.', T.read(S[1], G); assert S[2:111] == T.split(raw)[2:111]; print(S[1].hex(' '), '|', T.split(raw)[1].hex(' '))
