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
    return bytes(d)


def cols(d, *at):
    for o in at:
        v = struct.unpack_from('<H', d, o)[0]; assert v & 0xff == 14, hex(o); struct.pack_into('<H', d, o, v & 0xff00 | COLS)


def adv(d):
    d = bytearray(d)
    cols(d, 0x550a, 0x5cac, 0x5cda, 0x5cfc, 0x5d20, 0x431ce, 0x431fc, 0x4321e, 0x43242)
    put(d, 0x5d80, 0x8cf48704, AT['grid1'], '<I'); put(d, 0x4326c, 0x8cf4a73a, AT['grid2'], '<I')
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


if __name__ == '__main__':
    import glob
    print({k: hex(v) for k, v in AT.items()}, hex(PIX))
    boot(open('work/s2d1/1_SK2.BIN', 'rb').read()); adv(open('work/s2d1/SAKURA1/SK2_ADV.BIN', 'rb').read())
    for f in sorted(glob.glob('work/s2d?/SAKURA2/M[0-9][0-9]DC.BIN') + glob.glob('work/s2d?/SAKURA2/SLGGOVER.BIN')):
        try: battle(open(f, 'rb').read())
        except AssertionError as e: print(f, e)
