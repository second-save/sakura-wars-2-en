"""PAKFILE archives (*.PFS): 'PAKFILE\\0', u32be count, then (name[16], u32be sector, u32be size)*count; 2048-byte sectors."""
import struct, sys, os


def read(d):
    n = struct.unpack_from('>I', d, 8)[0]
    out = []
    for i in range(n):
        name, sec, size = struct.unpack_from('>16sII', d, 16 + i * 24)
        out.append((name.rstrip(b'\0').decode(), sec, size))
    return out


def members(d):
    return {n: d[s * 2048:s * 2048 + z] for n, s, z in read(d)}


def rebuild(d, new):
    """Archive d with the members in `new` {name: bytes} replaced; members keep their order."""
    ent = read(d)
    n = len(ent)
    first = min(s for _, s, _ in ent)
    head = bytearray(d[:first * 2048])
    body = bytearray()
    for i, (name, s, z) in enumerate(ent):
        b = new.get(name, d[s * 2048:s * 2048 + z])
        struct.pack_into('>II', head, 16 + i * 24 + 16, first + len(body) // 2048, len(b))
        body += b + b'\0' * (-len(b) % 2048)
    return bytes(head + body)


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    os.makedirs(sys.argv[2], exist_ok=True)
    for n, b in members(d).items():
        open(os.path.join(sys.argv[2], n), 'wb').write(b)
