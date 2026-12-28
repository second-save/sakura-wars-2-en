"""Sakura 2 programs: text box of 20x3 cells instead of 14x3 (docs/formats-sw2.md, Text box).
boot(d), adv(d), battle(d): patched copies of 1_SK2.BIN, SK2_ADV.BIN, M*DC.BIN / SLGGOVER.BIN. Every original word is checked."""
import struct
B, A = 0x8c010000, 0x8cec0000
COLS, ROWS = 20, 3
N = COLS * ROWS
FONT = 0x8c190474
FREE_CELL = 101 * 32                    # font cells from here on hold the slots' pixels: Pairs must not use them
PIX = (FONT + 4 + FREE_CELL * 512 + 31) & ~31
assert PIX + N * 0x800 <= FONT + 1785860
OLD = 0x8c13daa0                        # old pixel buffer (0x15000 bytes), now the small arrays and the grids
SIZES = (('names', 12), ('mem', 44), ('quads', 96), ('flags', 1), ('trims', 8), ('codes', 2), ('grid1', 2), ('grid2', 2), ('grid3', 2))
AT, _p = {}, OLD
for _n, _s in SIZES:
    AT[_n] = _p; _p = (_p + N * _s + 31) & ~31
assert _p < OLD + 0x15000


def put(d, o, old, new, fmt='<H'):
    v = struct.unpack_from(fmt, d, o)[0]
    assert v == old, '%x: %x, not %x' % (o, v, old)
    struct.pack_into(fmt, d, o, new)


def boot(d):
    d = bytearray(d); L = lambda o, a, b: put(d, o, a, b, '<I')
    for o, old, new in ((0x1038, 0x8c13d894, 'names'), (0x39e08, 0x8c13d894, 'names'), (0x103c, 0x8c1532a4, 'mem'), (0x1064, 0x8c1539dc, 'quads'),
                        (0x1298, 0x8c1539dc, 'quads'), (0x1074, 0x8c1549a4, 'flags'), (0x1170, 0x8c1549a4, 'flags'), (0x1294, 0x8c1549a4, 'flags'),
                        (0x1078, 0x8c1549d0, 'trims'), (0x116c, 0x8c1549d0, 'trims'), (0x12a8, 0x8c1549d0, 'trims'), (0x1154, 0x8c154b20, 'codes'),
                        (0x12ac, 0x8c154b20, 'codes')):
        L(o, old, AT[new])
    L(0x1040, OLD, PIX); L(0x39e0c, 42, N)
    for o, old, new in ((0xeea, 0xec2a, 0xec00 | N), (0x10ba, 0xe32a, 0xe300 | N), (0x125e, 0xe32a, 0xe300 | N),        # cells
                        (0xef0, 0xea14, 0xea80), (0x11ac, 0x7814, 0x7880),        # texture ids 20.. -> -128.., used by nothing else
                        (0xf44, 0xe60e, 0xe600 | COLS), (0x11f0, 0x880e, 0x8800 | COLS), (0x11f6, 0x881c, 0x8800 | 2 * COLS)):
        put(d, o, old, new)
    for o, old, new in ((0x3340c, 'サクラ大戦２', 'Sakura Wars 2'), (0x3341c, 'サクラ大戦２  %2s話%2s  %2s:%02s', 'Sakura Wars 2  Ep.%2s%2s  %2s:%02s'), (0x33440, 'サクラ大戦２ 追加シナリオ', 'Sakura Wars 2 Extra Story')):       # memory card comments
        j = old.encode('cp932'); n = len(j) + 1
        while d[o + n] == 0: n += 1
        assert d[o:o + len(j)] == j and len(new) < n; d[o:o + n] = new.encode().ljust(n, b'\0')
    # comments of the files in the console's own memory card screen: 16 half-width characters
    for o, old, new in ((0x332c4, 'ｻｸﾗ2 ｼｽﾃﾑ ﾌｧｲﾙ', 'SakuraWars2 Sys.'), (0x332d4, 'ｻｸﾗ2 ｾｰﾌﾞﾌｧｲﾙ', 'SakuraWars2 Save'), (0x332e4, 'ｻｸﾗ2 ﾁｭｳﾀﾞﾝﾌｧｲﾙ', 'Sakura2 Suspend'),
                        (0x332f4, 'ｻｸﾗ2 ﾂｲｶｼﾅﾘｵﾃﾞｰﾀ', 'Sakura2 Extra'), (0x33304, 'ｻｸﾗ2 ﾎﾞﾘｭｰﾑｱｲｺﾝ', 'Sakura2 Icon'), (0x3c4ec, 'ｻｸﾗ2ｾｰﾌﾞ', 'SakuraWars2 Save')):
        j = old.encode('cp932').ljust(16, b'\0'); assert d[o:o + 16] == j, old; d[o:o + 16] = new.encode().ljust(16, b'\0')
    return bytes(d)


def cols(d, *at):
    for o in at:
        v = struct.unpack_from('<H', d, o)[0]; assert v & 0xff == 14, hex(o); struct.pack_into('<H', d, o, v & 0xff00 | COLS)


def adv(d):
    d = bytearray(d)
    cols(d, 0x550a, 0x5cac, 0x5cda, 0x5cfc, 0x5d20, 0x431ce, 0x431fc, 0x4321e, 0x43242)
    put(d, 0x5d80, 0x8cf48704, AT['grid1'], '<I'); put(d, 0x4326c, 0x8cf4a73a, AT['grid2'], '<I')
    put(d, 0x5a3a, 0x8b02, 0x8b07)      # scenes that can't be skipped: letters left when the voice ends still appear (English has more than the voice's ticks)
    return bytes(d)


def battle(d):
    """offsets from the drawer literal, which every battle module has once"""
    p = struct.pack('<I', 0x8c0110b0); j = d.find(p); assert d.count(p) == 1
    d = bytearray(d); k = j - 0x2f058
    cols(d, 0x2ea70 + k, 0x2efb0 + k, 0x2efe8 + k, 0x2f00a + k)
    put(d, 0x2f024 + k, 0xe42a, 0xe400 | N)
    base = struct.unpack_from('<I', d, 0x2f064 + k)[0]
    put(d, 0x2f068 + k, 0x8cb6f240 - base, AT['grid3'] - base & 0xffffffff, '<I'); put(d, 0x2f054 + k, 0x8cb6f240, AT['grid3'], '<I')
    return bytes(d)


ADV_W = PIX + N * 0x800                 # byte table in the font sheet: advance of code 0x8140 + i in the system windows
assert ADV_W + 0x9fff - 0x8140 <= FONT + 1785860


def sh4(src, labels=None):
    """tiny SH-4 assembler: one 'op args' per line, 'name:' labels, '.long v', '.word v'"""
    R = lambda x: int(x.strip('@r+-')); out, at, pc = [], dict(labels or {}), 0
    lines = [l.split(';')[0].strip() for l in src.strip().splitlines()]; lines = [l for l in lines if l]
    for l in lines:
        if l.endswith(':'): at[l[:-1]] = pc
        else: pc += 4 if l.startswith('.long') else 2
    pc = 0
    two = {'mov': 0x6003, 'add': 0x300c, 'extu.w': 0x600d, 'extu.b': 0x600c, 'cmp/eq': 0x3000, 'cmp/hs': 0x3002, 'sub': 0x3008, 'tst': 0x2008, 'cmp/gt': 0x3007, 'cmp/ge': 0x3003, 'swap.b': 0x6008}
    for l in lines:
        if l.endswith(':'): continue
        op, _, a = l.partition(' '); a = [x.strip() for x in a.split(',')] if a else []
        if op == '.long': v = int(a[0], 0); out += [v & 0xffff, v >> 16]; pc += 4; continue
        if op == '.word': w = int(a[0], 0)
        elif op in ('nop', 'rts'): w = {'nop': 9, 'rts': 0xb}[op]
        elif op in ('bt', 'bf', 'bra', 'bsr'):
            d = (at[a[0]] - pc - 4) // 2
            assert -128 <= d < 128 or op in ('bra', 'bsr'); w = {'bt': 0x8900 | d & 255, 'bf': 0x8b00 | d & 255, 'bra': 0xa000 | d & 4095, 'bsr': 0xb000 | d & 4095}[op]
        elif op == 'mov.l' and a[0] in at:
            assert at[a[0]] % 4 == 0; d = (at[a[0]] - (pc & ~3) - 4) // 4; assert 0 <= d < 256; w = 0xd000 | R(a[1]) << 8 | d
        elif op == 'mov.w' and a[0] in at: d = (at[a[0]] - pc - 4) // 2; assert 0 <= d < 256; w = 0x9000 | R(a[1]) << 8 | d
        elif op == 'jsr': w = 0x400b | R(a[0]) << 8
        elif op == 'shll2': w = 0x4008 | R(a[0]) << 8
        elif op == 'shll': w = 0x4000 | R(a[0]) << 8
        elif op == 'shlr': w = 0x4001 | R(a[0]) << 8
        elif op == 'shlr8': w = 0x4019 | R(a[0]) << 8
        elif op == 'shar': w = 0x4021 | R(a[0]) << 8
        elif op == 'sts.l': w = 0x4022 | R(a[1]) << 8
        elif op == 'lds.l': w = 0x4026 | R(a[0]) << 8
        elif op == 'mov' and a[0][0] == '#': w = 0xe000 | R(a[1]) << 8 | int(a[0][1:], 0) & 255
        elif op == 'add' and a[0][0] == '#': w = 0x7000 | R(a[1]) << 8 | int(a[0][1:], 0) & 255
        elif op == 'and': w = 0xc900 | int(a[0][1:], 0)            # and #i,r0
        elif op in two: w = two[op] | R(a[1]) << 8 | R(a[0]) << 4
        elif op == 'mov.l' and a[1].startswith('@-'): w = 0x2006 | R(a[1]) << 8 | R(a[0]) << 4
        elif op in ('mov.l', 'mov.w') and a[0].endswith('+'): w = (0x6006 if op == 'mov.l' else 0x6005) | R(a[1]) << 8 | R(a[0]) << 4
        elif op == 'mov.l': w = 0x6002 | R(a[1]) << 8 | R(a[0]) << 4
        elif op == 'mov.w': w = 0x6001 | R(a[1]) << 8 | R(a[0]) << 4
        elif op == 'mov.b.x': w = 0x000c | R(a[1]) << 8 | R(a[0]) << 4   # mov.b @(r0,rm),rn
        elif op == 'mov.w.to': w = 0x0005 | R(a[1]) << 8 | R(a[0]) << 4  # mov.w rm,@(r0,rn)
        elif op == 'mul.l': w = 0x0007 | R(a[1]) << 8 | R(a[0]) << 4
        elif op == 'sts.macl': w = 0x001a | R(a[0]) << 8
        elif op == 'cmp/pl': w = 0x4015 | R(a[0]) << 8
        elif op == 'shlr16': w = 0x4029 | R(a[0]) << 8
        elif op == 'mov.w.x': w = 0x000d | R(a[1]) << 8 | R(a[0]) << 4   # mov.w @(r0,rm),rn
        else: raise ValueError(l)
        out.append(w); pc += 2
    return struct.pack('<%dH' % len(out), *out)


# message(r4 number, r5 x, r6 y, r7 port*2+slot, stack: free blocks): letters are placed by their width.
# codes: 1 new line, 2 number of blocks, 3 port letter, 4 slot number, 0x0d0a end, others = character
MSG = """
mov.l r8,@-r15
mov.l r9,@-r15
mov.l r10,@-r15
mov.l r11,@-r15
mov.l r12,@-r15
mov.l r13,@-r15
mov.l r14,@-r15
sts.l pr,@-r15
mov r15,r0
add #32,r0
mov.l @r0,r13
extu.b r13,r13          ; blocks
mov.l tab,r0
shll2 r4
add r4,r0
mov.l @r0,r8            ; text
mov.l left,r9
add r5,r9
mov r9,r10              ; line start, x
mov r6,r11              ; y
extu.b r7,r12           ; port and slot
next:
mov.w @r8+,r6
extu.w r6,r6
mov.l end,r0
cmp/eq r0,r6
bt done
mov #1,r0
cmp/eq r0,r6
bt line
mov #2,r0
cmp/eq r0,r6
bt number
mov #3,r0
cmp/eq r0,r6
bt port
mov #4,r0
cmp/eq r0,r6
bt slot
bsr put
nop
bra next
nop
line:
mov r9,r10
add #16,r11
bra next
nop
port:
mov r12,r0
shlr r0
and #3
add #10,r0
bra one
nop
slot:
mov r12,r0
and #1
add #1,r0
one:
bsr digit
nop
bra next
nop
number:                 ; without leading zeros; r14 = started
mov #0,r14
mov #0,r2
mov #100,r1
h:
cmp/hs r1,r13
bf t
sub r1,r13
add #1,r2
bra h
nop
t:
mov r2,r0
tst r0,r0
bt tens
mov #1,r14
bsr digit
nop
tens:
mov #0,r2
mov #10,r1
t1:
cmp/hs r1,r13
bf t2
sub r1,r13
add #1,r2
bra t1
nop
t2:
mov r2,r0
add r2,r14
tst r14,r14
bt units
bsr digit
nop
units:
mov r13,r0
bra one
nop
digit:                  ; r0 = 0-9, 10-13 = A-D
mov.l digits,r1
shll r0
mov.w.x r1,r6
extu.w r6,r6
put:                    ; draw r6 at r10,r11 and move on
sts.l pr,@-r15
mov.l r6,@-r15
mov r10,r4
mov r11,r5
mov.l draw,r2
jsr @r2
mov #9,r7
mov.l @r15+,r0
mov.l first,r1
sub r1,r0
mov.l widths,r1
mov.b.x r1,r2
add r2,r10
lds.l @r15+,pr
rts
nop
done:
lds.l @r15+,pr
mov.l @r15+,r14
mov.l @r15+,r13
mov.l @r15+,r12
mov.l @r15+,r11
mov.l @r15+,r10
mov.l @r15+,r9
rts
mov.l @r15+,r8
%s
tab:
.long %d
left:
.long 0xffffff64
end:
.long 0x0d0a
first:
.long 0x8140
widths:
.long %d
draw:
.long %d
digits:
.long %d
"""


def windows(d, msgs, digits):
    """System windows of SK2_ADV.BIN or SLGNTSV.BIN. msgs: [(columns, rows, codes)], digits: codes of 0-9 A-D"""
    d = bytearray(d); pro = bytes.fromhex('e62fd62fc62fb62fa62f962f862f224fe87f3dd2'); f = d.find(pro); assert d.count(pro) == 1
    draw = d.find(bytes.fromhex('6d63224f2033'), f, f + 0x2b0) - 2; assert draw > f + 0x280
    size, tab = struct.unpack_from('<2I', d, f + 0x114); base = A if len(d) > 300000 else 0x8cf3e000
    s, t = size - base, tab - base; n = 116; text = struct.unpack_from('<I', d, t)[0] - base
    assert len(msgs) == n and s - text == 0x316a and t - s == 0x1d2
    blob, seen = bytearray(struct.pack('<14H', *digits)), {}
    for i, (c, r, u) in enumerate(msgs):
        b = struct.pack('<%dH' % (len(u) + 1), *u, 0x0d0a)
        if b not in seen: seen[b] = len(blob); blob += b
        struct.pack_into('<2H', d, s + 4 * i, c, r); struct.pack_into('<I', d, t + 4 * i, base + text + seen[b])
    assert len(blob) <= s - text, 'system messages: %d bytes too many' % (len(blob) - (s - text))
    d[text:text + len(blob)] = blob
    a = (tab, ADV_W, base + draw, base + text); code = sh4(MSG % (('',) + a))
    # literals are at 4-byte addresses
    assert f % 4 == 0 and len(code) <= draw - f; d[f:f + len(code)] = code
    return bytes(d)


if __name__ == '__main__':
    import glob
    print({k: hex(v) for k, v in AT.items()}, hex(PIX))
    boot(open('work/s2d1/1_SK2.BIN', 'rb').read()); adv(open('work/s2d1/SAKURA1/SK2_ADV.BIN', 'rb').read())
    for f in sorted(glob.glob('work/s2d?/SAKURA2/M[0-9][0-9]DC.BIN') + glob.glob('work/s2d?/SAKURA2/SLGGOVER.BIN')):
        try: battle(open(f, 'rb').read())
        except AssertionError as e: print(f, e)


# card game tutorial (0000DAIF.BIN): draws message r4 at r5, r6 (320x240 units) and its box. The original steps 16 units a letter;
# here r14 counts pixels and every letter has the width of the table in the font sheet
CARD = """
mov.l r14,@-r15
mov.l r13,@-r15
mov.l r12,@-r15
mov.l r11,@-r15
mov.l r10,@-r15
mov.l r9,@-r15
mov.l r8,@-r15
sts.l pr,@-r15
mov.l r6,@-r15
mov r5,r11
bsr text
mov r6,r12
mov r0,r10
mov r11,r14
shll r14
mov r14,r13
mov #0,r8
mov #0x2f,r9
next:
mov.w @r10+,r0
extu.w r0,r0
mov r0,r1
shlr8 r1
cmp/eq r9,r1
bt line
mov #16,r2
cmp/hs r2,r1
bf end
swap.b r0,r0
mov.l first,r1
sub r1,r0
mov.l widths,r1
mov.b.x r1,r7
mov r14,r5
add r7,r14
shar r5
mov r8,r4
mov r12,r6
bsr letter
add #1,r8
bra next
nop
line:
cmp/gt r13,r14
bf less
mov r14,r13
less:
mov r11,r14
shll r14
bra next
add #16,r12
end:
cmp/gt r13,r14
bf last
mov r14,r13
last:
shar r13
mov r13,r6
mov r12,r7
add #15,r7
mov.l @r15+,r5
mov #63,r2
mov.l r2,@-r15
mov.l r3,@-r15
bsr box
mov r11,r4
add #8,r15
lds.l @r15+,pr
mov.l @r15+,r8
mov.l @r15+,r9
mov.l @r15+,r10
mov.l @r15+,r11
mov.l @r15+,r12
mov.l @r15+,r13
rts
mov.l @r15+,r14
%s
first:
.long 0x8140
widths:
.long %d
"""


def cards(d):
    d = bytearray(d); at, end = 0x16cbc, 0x16d62; assert d[at:at + 16] == bytes.fromhex('e62fd62fc62fb62fa62f962f862f224f') and d[end:end + 4] == bytes.fromhex('e62fd62f')
    lab = {'text': 0x16ace - at, 'letter': 0x16ade - at, 'box': 0x16b80 - at}; grey = '.word 0x%04x' % (0x9300 | (0x16dce - at - (0x74 + 4)) // 2)
    src = CARD.replace('mov.l r3,@-r15', grey + '\nmov.l r3,@-r15')
    for pad in ('', 'nop'):
        try: code = sh4(src % (pad, ADV_W), lab)
        except AssertionError: continue
        break
    assert len(code) <= end - at, len(code); assert code[0x74:0x74 + 2] == struct.pack('<H', int(grey[6:], 0)); d[at:at + len(code)] = code
    return bytes(d)
