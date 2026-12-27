"""PAK0 archives of the online games (sectors: "PAK0", count, offsets; entries "PMDL", stored size - 8, unpacked size, stream size, PRS stream)."""
import struct
from prs import pack, unpack


def entries(d):
    """[(offset, room, unpacked data or None when it isn't packed)]"""
    n, = struct.unpack_from('<I', d, 4); at = list(struct.unpack_from('<%dI' % n, d, 8)); o = []
    for a, e in zip(at, at[1:] + [len(d)]): o.append((a, e - a, unpack(d[a + 16:]) if d[a:a + 4] == b'PMDL' and struct.unpack_from('<I', d, a + 4)[0] - 12 <= struct.unpack_from('<I', d, a + 12)[0] <= struct.unpack_from('<I', d, a + 4)[0] else None))
    return o


def put(d, a, room, data):
    """writes an entry back into its place (bytearray)"""
    s = pack(data); assert len(s) + 16 <= room, 'entry %x: %d bytes, room %d' % (a, len(s) + 16, room)
    d[a:a + room] = (b'PMDL' + struct.pack('<3I', len(s) + 8, len(data), len(s)) + s).ljust(room, b'\0')


if __name__ == '__main__':
    import ex; from gdi import Gdi
    g = Gdi(ex.disc('ont'))
    for f in sorted(g.files):
        if not f.endswith('.PAK'): continue
        d = g.read(f)
        if d[:4] != b'PAK0': print(f, d[:4]); continue
        E = entries(d); print(f, [(hex(a), r, len(x) if x else d[a:a + 4], struct.unpack_from('<3I', d, a + 4) if x else 0, x.count(b'PVRT') if x else 0) for a, r, x in E][:6])
        for a, r, x in E[:1]:
            if x and r < 60000: s = pack(x); assert unpack(s) == x; print('   repacked %d, was %d' % (len(s), struct.unpack_from('<I', d, a + 12)[0]))
