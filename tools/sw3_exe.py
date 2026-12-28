"""Program changes of Sakura 3 and 4 (1ST_READ.BIN at 8c010000): letters placed by their width, wider text grids. program() does all; AT = where the same routines are in each game"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sw2_exe import sh4
BASE = 0x8c010000
ROOM = 96                               # room for the routine WIDTH
AT = {'sw3': dict(type=0x8c10cb2e, hangup=0x8c22106b, put=(0x8c0f2f44, 0x8c0f300c), mod=0x8c0db8bc, line=0x8c0f2e10, grid=0x8c0f2556, ascii=0x8c0f28ac, asciiend=0x8c0f28fc, skip=0x8c0f291a, next=0x8c0f2bf6,
                  strlen=(0x8c117ef0, 0x8c0d56b0), centre=0x8c117e40, table=0x8c22d574),   # table of the widths: over the texts of the developers' battle map selector
      'sw4': dict(type=0x8c1008a6, hangup=0x8c21a4ff, put=(0x8c14de90, 0x8c14df50), mod=0x8c0dd160, line=0x8c14dd68, grid=0x8c14d4be, ascii=0x8c14d808, asciiend=0x8c14d858, skip=0x8c14d876, next=0x8c14db52,
                  strlen=(0x8c10bfc8, 0x8c0d6dfc), centre=0x8c10bf18, table=None,                 # None: in the room the English menu texts leave
                  spare=[[0x8c220b1d, 0x8c220c2b], [0x8c220d88, 0x8c220f34], [0x8c2269ac, 0x8c226a84]])}         # developers' error texts, dialog test, battle map names
FIRST, COUNT = 0x8140, 0x313            # codes with a width: 8140 (space, signs) .. 829a (letters) .. 8452 (accents, see sw3_font); 0 = keep the advance of the text
CELL = 26                               # widths are for letters of this size; other sizes are scaled

# 8c0f2f44: put one character into the grid (r4 object, r5 code). The original, written shorter, + the width table
PUT = """
mov.l r14,@-r15
mov.l r13,@-r15
sts.l pr,@-r15
mov r4,r13
extu.w r5,r14
.word 0x50d6            ; mov.l @(24,r13),r0: cells
tst r0,r0
bt end
.word 0x50d7            ; mov.l @(28,r13),r0: lines
tst r0,r0
bt end
mov #34,r0
mov.w.x @r13,r5
mov #36,r0
mov.w.x @r13,r4
mov #40,r0
mov.w.x @r13,r0
mov.l mod,r1
jsr @r1
add r0,r4
mov r0,r1
mov #32,r0
mov.w.x @r13,r3         ; columns
mul.l r1,r3
sts.macl r3
mov #38,r0
mov.w.x @r13,r0
add r0,r3
mov #14,r0
mul.l r0,r3
sts.macl r3
.word 0x50d6
add r0,r3               ; r3 = cell
.word 0x23e1            ; mov.w r14,@r3
mov #42,r0
mov.w.x @r13,r0
and #15
.word 0x803c            ; +12 colour
mov #44,r0
mov.w.x @r13,r0
.word 0x8131            ; +2 width and height
extu.b r0,r1
mov #54,r0
mov.w.x @r13,r0
.word 0x8132            ; +4 offset
mov #56,r0
mov.w.x @r13,r0
.word 0x8133            ; +6
mov #48,r0
mov.w.x @r13,r0
.word 0x8135            ; +10 advance down
mov #46,r0
mov.w.x @r13,r6
mov.l first,r0
sub r0,r14
mov.w count,r0
cmp/hs r0,r14
bt old
mov.l table,r0
mov.b.x @r14,r2
extu.b r2,r2
tst r2,r2
bt old
mul.l r2,r1
sts.macl r6
mov.w scale,r0
mul.l r0,r6
sts.macl r6
shlr16 r6
old:
mov r6,r0
.word 0x8134            ; +8 advance
mov #38,r0
mov.w.x @r13,r1
add #1,r1
mov.w.to r1,@r13
mov #32,r0
mov.w.x @r13,r0
cmp/ge r0,r1
bf end
mov.l line,r0
jsr @r0
mov r13,r4
end:
lds.l @r15+,pr
mov.l @r15+,r13
rts
mov.l @r15+,r14
"""
LIT = """
mod:
.long 0x%%x
line:
.long 0x%%x
first:
.long 0x%x
table:
.long 0x%%x
count:
.word 0x%x
scale:
.word 0x%x
""" % (FIRST, COUNT, 65536 // CELL + 1)
# 8c0f2556: grid of r5 columns, r13 rows -> three times the columns
GRID = """
cmp/pl r5
bf none
mov r5,r0
shll r5
add r0,r5
mov #32,r0
mov.w.to r5,@r14
mov #34,r0
mov.w.to r13,@r14
mov #14,r0
mul.l r5,r13
sts.macl r5
mul.l r0,r5
sts.macl r5
nop
"""


# 8c0f28ac, in the parser of texts: a byte 20..7e is now a letter too (table of codes), half the size of the full-width codes. The rest works as before
ASCII = """
mov r3,r0
.word 0xc880            ; tst #0x80,r0
bt signs
.word 0x51f2            ; mov.l @(8,r15),r1
.word 0x6014            ; mov.b @r1+,r0
extu.b r0,r0
.word 0x1f12            ; mov.l r1,@(8,r15)
mov r3,r5
.word 0x4518            ; shll8 r5
.word 0x250b            ; or r0,r5
call:
mov r14,r4
mov.l cell,r0
jsr @r0
nop
bra next
nop
letter:
mov #32,r0
cmp/hs r0,r3
bf none
mov.l codes,r1
mov r3,r0
shll r0
mov.w.x @r1,r5
extu.w r5,r5
bra call
nop
none:
bra next
nop
cell:
.long %d
codes:
.long %d
"""


# r4 = text -> r0 = its width in dots, for the lists of answers (8c117df0), which centred by number of characters
WIDTH = """
mov #0,r0
mov.l first,r5
mov.l count,r6
mov.l table,r7
loop:
.word 0x6144            ; mov.b @r4+,r1
extu.b r1,r1
tst r1,r1
bt end
mov #64,r2
shll r2
cmp/hs r2,r1             ; one-byte signs have no width
bf loop
.word 0x6244            ; mov.b @r4+,r2
extu.b r2,r2
.word 0x4118            ; shll8 r1
.word 0x212b            ; or r2,r1
sub r5,r1
cmp/hs r6,r1
bt wide
add r7,r1
.word 0x6110            ; mov.b @r1,r1
extu.b r1,r1
tst r1,r1
bf sum
wide:
mov #28,r1
sum:
add r1,r0
bra loop
nop
end:
rts
nop
first:
.long %d
count:
.long %d
table:
.long %d
"""


def answers(d, A, at, table):
    """lists of answers centred by their real width; at = free room for the routine"""
    code = sh4(WIDTH % (FIRST, COUNT, table)); assert len(code) <= ROOM; d[at - BASE:at - BASE + len(code)] = code
    a, old = A['strlen']; put(d, a, struct.pack('<I', at), a + 4, struct.pack('<I', old))
    for o, old in (0, 0x4001), (14, 0x00c7), (16, 0x001a): a = A['centre'] + o; put(d, a, struct.pack('<H', 9), a + 2, struct.pack('<H', old))


def put(d, a, new, end, old):
    o = a - BASE; assert len(new) <= end - a, 'too long: %d of %d' % (len(new), end - a); assert d[o:o + len(old)] == old, hex(a); d[o:o + len(new)] = new


def text(d, A, widths, table):
    """d = bytearray of the program; widths = {code: advance at size 26}"""
    d[table - BASE:table - BASE + COUNT] = bytes(int(widths.get(FIRST + i, 0)) for i in range(COUNT))
    src = PUT + 'nop\n' * (words(PUT) % 2)      # literals on a multiple of 4
    a, e = A['put']; put(d, a, sh4(src + LIT % (A['mod'], A['line'], table)), e, bytes.fromhex('e62fd62f224f436d536e'))
    put(d, A['grid'], sh4(GRID, {'none': 60}), A['grid'] + 30, bytes.fromhex('15451b8b154d198b20e0'))


def short(s, sjis):
    """English of a program text -> bytes: one per letter, full-width where the parser or printf would take the sign for a command (windows are split at plain spaces: 8c1dfbb0)"""
    out = b''
    for k, p in enumerate(re.split(r'(@x|@[A-Za-z]{1,2}-?\d+(?:,-?\d+)*|%-?\d*[a-z])', s)):
        if k % 2: out += p.encode(); continue
        for i, c in enumerate(p): out += c.encode() if c == '\n' or '!' <= c <= '~' and c not in '@/*&%' and not (i == 0 and k and c in '0123456789,') else sjis(c)
    return out


def ascii(d, A, table, code):
    """the parser knows single-byte letters, ` = a blank in one byte (sw3_mod.put); table = address of 95 free words"""
    struct.pack_into('<95H', d, table - BASE, *[code(' ' if c == 96 else chr(c)) for c in range(32, 127)]); a, e, k = A['ascii'], A['asciiend'], A['skip']
    new = sh4(ASCII % (A['put'][0], table - 64), {'signs': e - a, 'next': A['next'] - a}); put(d, a, new, e, d[a - BASE:a - BASE + 2])
    put(d, k, struct.pack('<H', 0xa000 | (a + new.index(bytes.fromhex('20e0')) - k - 4) // 2 & 4095), k + 2, bytes.fromhex('6ca1'))


def typing(d, a):
    """the typing effect counts two-byte signs only: it now also counts ` (blank in one byte), so English appears word by word. Room: a second loading of the same byte"""
    put(d, a + 2, struct.pack('<4H', 0x8860, 0x8b00, 0x73ff, 9), a + 10, bytes.fromhex('de01e3601c000c61')); put(d, a, bytes.fromhex('1360'), a + 2, b'')       # mov r1,r0; cmp/eq #96,r0; bf; add #-1,r3


def hangup(d, a):
    """a text without a pointer of its own (the program adds 1 to the one before): replaced in its place"""
    o = a - BASE; e = d.index(b'\0', o); t = b"(To`hang`up`the`portable`Kinematron,//I`press`the`blue`button...)"; assert d[o:o + 4] == '（携'.encode('cp932') and len(t) <= e - o; d[o:e] = t.ljust(e - o, b'\0')


def pack(d, base, T, spare=0, extra=()):
    """T = {address: (new bytes, offsets of its pointers)}: put the new texts into the room of the old ones. extra = more room [start, end]. Returns the free areas"""
    old, free = bytes(d), []
    for a in sorted(T):
        e = old.index(b'\0', a - base) + 1
        while e % 4 and e < len(old) and old[e] == 0: e += 1
        e += base
        if free and free[-1][1] >= a: free[-1][1] = e
        else: free.append([a, e])
        d[a - base:e - base] = bytes(e - a)
    for a, e in extra: free.append([a, e]); d[a - base:e - base] = bytes(e - a)
    N = {t for t, _ in T.values()}; need, room = sum(map(len, N)) + spare, sum(e - a for a, e in free); assert need <= room, 'texts: %d bytes, room for %d' % (need, room)
    hold = []
    if extra: big = max(free, key=lambda f: f[1] - f[0]); big[1] -= spare; hold = [[big[1], big[1] + spare]]       # the spare room in one piece
    for t in sorted(N, key=lambda t: (-len(t), t)):       # equal texts are stored once
        f = next(f for f in free if f[1] - f[0] >= len(t)); d[f[0] - base:f[0] - base + len(t)] = t
        for n, P in T.values():
            if n == t:
                for o in P: struct.pack_into('<I', d, o, f[0])
        f[0] += len(t)
    return hold + free


def options(d):
    """Sakura 4, options page: records of 16 bytes (text, x, y, flag "x is the middle", colour) in place of the Japanese padding with blanks; no frames, values in columns"""
    R = 0x8c22a048 - BASE; get = lambda r: struct.unpack_from('<I', d, R + 16 * r)[0]; on, off = get(25), get(24)
    void = d.index(b'\0', on - BASE) + BASE
    def put(r, t, x): assert struct.unpack_from('<h', d, R + 16 * r + 4)[0] in (310, 320), r; struct.pack_into('<Ih', d, R + 16 * r, t, x)
    for r, x in ((-3, 200), (-2, 320), (-1, 440)): put(r, get(r), x)
    for r in (0, 2): put(r, get(r), 245)
    for r in (1, 3): put(r, get(r), 395)
    for r in (6, 11, 15, 19, 23, 27, 31, 35, 39): put(r, void, 320)
    for r in (16, 20, 24, 28, 32): put(r, off, 400)
    for r in (17, 21, 25, 29, 33): put(r, on, 320)
    for r, x in ((7, 320), (8, 400), (9, 480), (12, 320), (13, 400), (36, 320), (37, 400)): put(r, get(r), x)


def program(d, game, widths, sjis, code):
    """Menu, place and memory card texts of exe.tsv, packed into the room of the Japanese ones; every pointer to a text follows it. Then the patches of the code. Returns the room left"""
    old, T, A = bytes(d), {}, AT[game]
    for l in open(os.path.join(os.path.dirname(__file__), '../text/%s/exe.tsv' % game), encoding='utf-8'):
        if l[0] == '#': continue
        a, t = l.rstrip('\n').split('\t'); a = int(a, 16)
        m = re.match(rb'(@fs22,22@fm24,0)?', old[a - BASE:]); c = re.match(r'(@t\d+,\d+)?', t)
        T[a] = m[0] + c[0].encode() + b'//'.join(short(x, sjis) for x in t[c.end():].split('/')) + b'\0', []
    for o in range(0, len(old) - 3, 4):
        v = struct.unpack_from('<I', old, o)[0]
        if v in T: T[v][1].append(o)
    assert all(P for _, P in T.values()), 'no pointer: ' + ' '.join('%x' % a for a in T if not T[a][1])
    if A['table']:
        o = A['table'] - BASE; e = d.index(b'Map Selector', o); assert d[o:o + 5] == b'No.01' and e - o >= COUNT; d[o:e] = bytes(e - o)
    for m in re.finditer(rb'(?<=\0)@x @[^\0]*\0', bytes(d)):      # Sakura 4 has blanks between the codes of its lists: they would be drawn now
        d[m.start():m.end()] = re.sub(rb'(@[a-z]+[\d,]*) ', rb'\1', m[0]).ljust(len(m[0]), b'\0')
    need = 191 + ROOM + 3 + (0 if A['table'] else COUNT); free = pack(d, BASE, T, need, A.get('spare', ())); f = next(f for f in free if f[1] - f[0] >= need); at = f[0] + 3 & ~3
    table = A['table'] or at + ROOM + 190
    if game == 'sw4': options(d)
    text(d, A, widths, table); answers(d, A, at, table); ascii(d, A, at + ROOM, code); typing(d, A['type']); hangup(d, A['hangup'])
    return sum(e - a for a, e in free) - need


def words(src): return len([l for l in (x.split(';')[0].strip() for x in src.splitlines()) if l and not l.endswith(':')])
