"""Program changes of Sakura 3 (1ST_READ.BIN at 8c010000): letters placed by their width, wider text grids."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sw2_exe import sh4
BASE = 0x8c010000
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
add r0,r4
mov.l mod,r0
jsr @r0
nop
mov #32,r3
mov r0,r1
mov r3,r0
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
mov.l count,r0
cmp/hs r0,r14
bt old
mov.l table,r0
mov.b.x @r14,r2
extu.b r2,r2
tst r2,r2
bt old
mul.l r2,r1
sts.macl r6
mov.l scale,r0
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
.long 0x8c0db8bc
line:
.long 0x8c0f2e10
first:
.long 0x%x
count:
.long 0x%x
table:
.long 0x%%x
scale:
.long 0x%x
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


def put(d, a, new, end, old):
    o = a - BASE; assert len(new) <= end - a, 'too long: %d of %d' % (len(new), end - a); assert d[o:o + len(old)] == old, hex(a); d[o:o + len(new)] = new


def text(d, widths):
    """d = bytearray of the program; widths = {code: advance at size 26}. The table replaces the texts of the developers' battle map selector"""
    o = d.index('No.01 : シャンゼリゼ(昼)'.encode('cp932')); end = d.index(b'Map Selector', o); assert end - o >= COUNT
    table = BASE + o; d[o:end] = bytes(int(widths.get(FIRST + i, 0)) for i in range(COUNT)).ljust(end - o, b'\0')
    src = PUT + 'nop\n' * (words(PUT) % 2)      # literals on a multiple of 4
    put(d, 0x8c0f2f44, sh4(src + LIT % table), 0x8c0f300c, bytes.fromhex('e62fd62f224f436d536e'))
    put(d, 0x8c0f2556, sh4(GRID, {'none': 0x8c0f2592 - 0x8c0f2556}), 0x8c0f2574, bytes.fromhex('15451b8b154d198b20e0'))


def words(src): return len([l for l in (x.split(';')[0].strip() for x in src.splitlines()) if l and not l.endswith(':')])
