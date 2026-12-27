"""Sakura 1 executable: English strings (text/sw1/{exe,mini,staff}.tsv) and code patches. patch(exe) -> exe"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batches, sw1_font
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x8c010000
ESC = {'\\n': '\n', '\\r': '\r', '\\t': '\t', '\\a': '\x07', '\\b': '\b'}


def rows(name):
    for l in open('%s/text/sw1/%s.tsv' % (ROOT, name), encoding='utf-8'):
        if l.strip() and l[0] != '#':
            a, t = l.rstrip('\n').split('\t')
            yield int(a, 16), t


def unesc(t):
    return re.sub(r'\\[nrtab]', lambda m: ESC[m[0]], t)


def wrap(t, px, lines, var='Kohran12'):
    """Wrap each forced line; values the game fills in (%x, \\a) count as `var`"""
    out = []
    head = re.match('[\n\r\t]*', t)[0]
    for part in t[len(head):].split('\n'):
        sub = re.sub('\x07', lambda m: '\x07' + var[1:], part)
        if not sub:
            out.append(''); continue
        W = batches.width
        batches.width = lambda s: W(s.replace('\x07', 'M'))
        try:
            r = batches.wrap(sub, px, 99)
        finally:
            batches.width = W
        assert r, t
        out += [x.replace('\x07' + var[1:], '\x07') for x in r]
    assert len(out) <= lines, (len(out), lines, t)
    return head + '\n'.join(out)


def strings(d):
    """{offset: English bytes}"""
    out = {}
    for a, t in rows('exe'):
        t = unesc(t)
        if len(t) > 44 and not t.startswith('Episode'):
            t = wrap(t, 500, d[a:d.index(b'\0', a)].count(b'\n') + 3)
        out[a] = t.encode('cp932')
    for a, t in rows('mini'):
        t = unesc(t)
        if '\r' in t:
            koi = 0x11e6f0 <= a < 0x11fdc8
            t = wrap(t, 236 if koi else 476, 4 if koi else 3)
            if not koi:                         # the text starts right at the portrait: one blank of air
                t = re.sub(r'(?m)^(\r?)(?=.)', r'\1 ', t)
            assert len(t) < 124, t              # the drawer has 128 sprites
        out[a] = t.encode('cp932')
    for a, t in rows('staff'):
        b = b''
        for part in re.split(r'(\{[^}]*\}|\\n)', t):
            if part == '\\n':
                b += b'\n'
            elif part[:1] == '{':
                b += part[1:-1].replace('t}', '\t').encode() if part not in ('{t}',) else b'\t'
            else:
                b += b''.join(b' ' if c == ' ' else sw1_font.full(c) for c in part)
        out[a] = b
    return out


def staff_overflow(px=616):
    """Staff roll lines that run past the screen: columns are 32 px"""
    W = sw1_font.widths(); bad = []
    for a, t in rows('staff'):
        x0 = tab = mark = 0; x = 0
        for part in re.split(r'(\{[^}]*\}|\\n)', t):
            if part == '\\n':
                x = x0
            elif part[:1] == '{':
                for n, c in re.findall(r'(\d*)([yxt+-])', part):
                    if c == 'x': x = x0 = int(n) * 32
                    elif c == 't' and n: tab = int(n) * 32
                    elif c == 't': x += tab
                    elif c == '+': mark = x
                    elif c == '-': x = mark
            else:
                x += sum(29 if c == '/' else 17 if c == '-' else W[c] for c in part)
                if x > px: bad.append((hex(a), x, part))
    return bad


def patch(d):
    refs = {}
    for o in range(0, len(d) - 3, 4):
        refs.setdefault(struct.unpack_from('<I', d, o)[0], []).append(o)
    x = bytearray(d)
    # strings: every translated string's old bytes form one pool, each English string takes the best-fitting hole
    S = strings(d)
    assert not staff_overflow(), staff_overflow()
    holes = []
    for a in sorted(S):
        assert refs.get(BASE + a), 'no pointer to %x' % a
        e = d.index(b'\0', a)
        while e % 4 != 3 and not d[e + 1]:
            e += 1
        x[a:e + 1] = bytes(e + 1 - a)
        if holes and holes[-1][1] == a:
            holes[-1][1] = e + 1
        else:
            holes.append([a, e + 1])
    holes = [[(s + 3) & ~3, e - ((s + 3) & ~3)] for s, e in holes]
    # the English needs ~4 KB more than the Japanese (full-width staff roll): reuse the texts of failed-assertion messages
    for m in re.finditer(rb'(?<=\0)[\x20-\x7e\n]{16,}\0+', d[:0x12e000]):
        if (b'assertion' in m[0] or b'.cxx' in m[0] or b' != NULL' in m[0]) and m.start() % 4 == 0:
            holes.append([m.start(), (m.end() - m.start()) & ~3])
    new = {}
    for a, b in sorted(S.items(), key=lambda k: -len(k[1])):
        if b in new:
            pos = new[b]
        else:
            n = (len(b) + 4) & ~3
            h = min((h for h in holes if h[1] >= n), key=lambda h: h[1])
            pos = new[b] = h[0]
            x[pos:pos + n] = b.ljust(n, b'\0')
            h[0] += n; h[1] -= n
        for o in refs[BASE + a]:
            struct.pack_into('<I', x, o, BASE + pos)
    print('exe: %d strings, %d bytes left' % (len(S), sum(h[1] for h in holes)))

    def w32(o, old, v):
        assert struct.unpack_from('<I', x, o)[0] == old, hex(o); struct.pack_into('<I', x, o, v)

    def w16(o, old, v):
        assert struct.unpack_from('<H', x, o)[0] == old, hex(o); struct.pack_into('<H', x, o, v)
    # font lookup: accept single-byte codes
    w32(0x25cbc, 0x8000, 0); w32(0x25dd8, 0x8000, 0)
    w16(0x31eae, 0x7a10, 0x7a09)        # staff roll: blank 16 -> 9 px
    # minigame text: draw ASCII as it is, advance by the glyph's own width (was: full-width form, 28 px); blank 14 -> 8 px
    c = [0x64c0,            # mov.b @r12,r4
         0x644c,            # extu.b r4,r4
         0x55f2,            # mov.l @(8,r15),r5
         0x5653,            # mov.l @(12,r5),r6
         0x5552,            # mov.l @(8,r5),r5
         0x61d2, 0x351c,    # mov.l @r13,r1; add r1,r5
         0x6192, 0x361c,    # mov.l @r9,r1; add r1,r6
         None, 0x430b, 0x0009,     # mov.l DRAW,r3; jsr @r3; nop
         0x64c0, 0x644c,
         0x7ff8,            # add #-8,r15
         None, 0x430b, 0x65f3,     # mov.l METRICS,r3; jsr @r3; mov r15,r5
         0x52f1,            # mov.l @(4,r15),r2
         0x7f08,            # add #8,r15
         0x63d2, 0x332c, 0x2d32,   # x += width
         0x62e2, 0x7201, 0x2e22,   # text pointer + 1
         None, 0x6312,      # mov.l SPEED,r1; mov.l @r1,r3
         None, 0x0009]      # bra 0x8c09eb68; nop
    at, lit = 0x8ea8a, [0x8c0eb022, 0x8c01c140, struct.unpack_from('<I', d, 0x8ecdc)[0]]
    pool = (at + 2 * len(c) + 3) & ~3
    k = 0
    for i, op in enumerate(c):
        pc = at + 2 * i
        if op is None:
            if k < 3:
                op = 0xd000 | (1 if k == 2 else 3) << 8 | (pool + 4 * k - ((pc & ~3) + 4)) // 4; k += 1
            else:
                op = 0xa000 | ((0x8eb68 - pc - 4) // 2 & 0xfff)
        struct.pack_into('<H', x, pc, op)
    struct.pack_into('<3I', x, pool, *lit)
    assert pool + 12 <= 0x8eb28
    # typewriter: two characters per tick. Its timer callback goes to a thunk in the space freed above
    t = pool + 12
    op = [0x2f86, 0x4f22, 0x6843,       # save r8, pr; mov r4,r8
          0xd304, 0x430b, 0x0009,       # mov.l TYPE,r3; jsr @r3; nop
          0xd302, 0x430b, 0x6483,       # again, mov r8,r4
          0x4f26, 0x000b, 0x68f6]       # lds.l @r15+,pr; rts; mov.l @r15+,r8
    lit = (t + 2 * len(op) + 3) & ~3
    for i, w in enumerate(op):
        pc = t + 2 * i
        struct.pack_into('<H', x, pc, w if w >> 8 != 0xd3 else 0xd300 | (lit - ((pc & ~3) + 4)) // 4)
    struct.pack_into('<I', x, lit, 0x8c0a0d98)
    assert lit + 4 <= 0x8eb28
    for o in refs[0x8c0a0e86]:
        struct.pack_into('<I', x, o, BASE + t)
    for o in range(0x8ea00, 0x8ea46, 2):
        if struct.unpack_from('<H', x, o)[0] & 0xf0ff == 0x700e:
            struct.pack_into('<H', x, o, struct.unpack_from('<H', x, o)[0] & 0xff00 | 8); break
    else:
        raise AssertionError('blank width')
    return bytes(x)


if __name__ == '__main__':
    d = open(ROOT + '/work/s1d1/1ST_READ.BIN', 'rb').read()
    assert d == open(ROOT + '/work/s1d2/1ST_READ.BIN', 'rb').read()
    o = patch(d)
    assert len(o) == len(d)
    open(ROOT + '/work/EN_READ.BIN', 'wb').write(o)
