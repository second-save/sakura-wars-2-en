"""The programs of Sakura 2 hold the packed size of many files as a constant beside their code. fix(program, base name, old size, new size) -> program, number of places"""
import struct


def places(d, n):
    """[(place, bytes)] of the constants n that a mov.w / mov.l @(disp,PC) reads"""
    out = []
    for w, fmt, op, back in ((2, '<H', 0x9000, 0x200), (4, '<I', 0xd000, 0x400)):
        if w == 2 and n > 0x7fff: continue
        b, i = struct.pack(fmt, n), -1
        while (i := d.find(b, i + 1)) >= 0:
            if i % w: continue
            for p in range(max(0, i - back - 4) & ~1, i, 2):
                c = struct.unpack_from('<H', d, p)[0]
                if c & 0xf000 == op and (p + 4 + (c & 255) * 2 if w == 2 else (p & ~3) + 4 + (c & 255) * 4) == i: out.append((i, w)); break
    return out


def fix(d, name, old, new):
    if name.encode() not in d or old == new: return d, 0
    L = places(d, old); d = bytearray(d)
    for i, w in L:
        assert w == 4 or new < 0x8000, (name, new); struct.pack_into('<H' if w == 2 else '<I', d, i, new)
    return bytes(d), len(L)


if __name__ == '__main__':
    import glob, os
    for f in sorted(set(glob.glob('work/s2d1/SAKURA[13]/*.CMP') + glob.glob('work/s2d1/SAKURA3/*.CG') + glob.glob('work/s2d1/SAKURA1/*.PAL'))):
        n, b = os.path.getsize(f), os.path.basename(f).split('.')[0]
        for p in glob.glob('work/s2d1/SAKURA1/*.BIN') + glob.glob('work/s2d1/SAKURA3/0000*.BIN') + ['work/s2d1/SAKURA2/SLGNTSV.BIN', 'work/s2d1/SAKURA2/SK2_SLG.BIN']:
            d = open(p, 'rb').read()
            if b.encode() in d and (L := places(d, n)): print(b, hex(n), os.path.basename(p), [(hex(i), w) for i, w in L])
