"""Sakura Taisen 1 message tables (ADVMACRO *tbl.bin, SLGMAP m??mes.bin), big-endian.
u16 index_words, u16 lip_start (words from offset 4), index (id, word offset from end of index)*, records, lip-sync blob.
record = cp932 string, zero-terminated and padded to a word, 0000-aligned, then u16 lip_length, u16 lip_offset (relative to the blob).
"""
import struct


def parse(d):
    """-> [(id, offset, text bytes, (lip_len, lip_off))], lip blob"""
    n, x = struct.unpack_from('>HH', d)
    b = 4 + 2 * n
    out = []
    for i in range(n // 2):
        id_, o = struct.unpack_from('>HH', d, 4 + 4 * i)
        a = e = b + 2 * o
        while d[e:e + 2] != b'\0\0':
            e += 2
        out.append((id_, o, d[a:e].rstrip(b'\0'), struct.unpack_from('>HH', d, e + 2)))
    return out, d[4 + 2 * x:]


def build(recs, lip):
    """Records keep their order in the file; records that share an offset (and are not split by translation) stay shared."""
    pos, body, at = {}, bytearray(), []
    for id_, o, t, tail in sorted(recs, key=lambda r: r[1]):
        k = (o, t)
        if k not in pos:
            pos[k] = len(body) // 2
            t += b' ' * (len(t) % 2)      # originals are always whole words; a trailing blank keeps the terminator one
            body += t + b'\0\0' + struct.pack('>HH', *tail)
    for id_, o, t, tail in recs:
        at.append((id_, pos[(o, t)]))
    idx = b''.join(struct.pack('>HH', *x) for x in at)
    lipw = (len(idx) + len(body)) // 2
    assert lipw < 0x10000, 'table too big: %#x words' % lipw
    return struct.pack('>HH', len(idx) // 2, lipw) + idx + bytes(body) + lip


if __name__ == '__main__':      # self-check: every original table round-trips
    import glob
    k = 0
    for f in glob.glob('work/s1d?/pfs/ADVMACRO/*tbl.bin') + glob.glob('work/s1d?/pfs/SLGMAP/m*mes.bin'):
        d = open(f, 'rb').read()
        r = build(*parse(d))
        if r != d:
            i = next((i for i in range(min(len(r), len(d))) if r[i] != d[i]), -1)
            print('DIFF', f, len(d), len(r), hex(i)); k += 1
    print('bad', k)
