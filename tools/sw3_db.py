"""Sakura 3 / 4 scripts (.SBX packed with PRS, .SBN plain). load(raw) -> (script, strings); save(raw, strings) -> new file. CLI: sw3_db.py FILE [from] [to] lists strings."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prs
MAGIC = b'\xba\xaf\x55\xcc'
ROOM = 0x48000                          # memory for a script; the text of the voices (LIPSYNC) comes right after it


def body(raw):
    assert raw[:4] == b'ASCR'; n, = struct.unpack_from('<I', raw, 4)
    if raw[8:12] in (MAGIC, b'\x24\xf7\x01\x65'): return raw[8:8 + n], None
    u, z = struct.unpack_from('<2I', raw, 8); return prs.unpack(raw[16:16 + z], u), n


def load(raw):
    d, _ = body(raw)
    if d[:4] != MAGIC: return d, []          # SLG/G01/E/EV01101.SBN: another kind, no Japanese inside
    at, n = struct.unpack_from('<2I', d, 4); o = struct.unpack_from('<%dI' % n, d, at) if n else ()
    return d, [d[at + x:d.index(b'\0', at + x)] for x in o]


def save(raw, S, edit=None):
    d, packed = body(raw)
    if edit: d = bytearray(d); edit(d); d = bytes(d)
    at, n = struct.unpack_from('<2I', d, 4); assert n == len(S)
    at_ = {}; p = 4 * n
    for s in S:
        if s not in at_: at_[s] = p; p += len(s) + 1              # equal texts are stored once
    o = [at_[s] for s in S]

    d = d[:at] + struct.pack('<%dI' % n, *o) + b''.join(s + b'\0' for s in at_)
    assert len(d) + 4 <= ROOM, 'script too long: %d' % len(d)
    if packed is None: d += b'@' * (4 - len(d) % 4); return b'ASCR' + struct.pack('<I', len(d)) + d + b'EOFC\0\0\0\0'
    d += b'@' * (4 - len(d) % 4); z = prs.pack(d); pad = bytes(-len(z) % 4)
    return b'ASCR' + struct.pack('<3I', 8 + len(z + pad), len(d), len(z)) + z + pad + b'CPRS\0\0\0\0EOFC\0\0\0\0'


if __name__ == '__main__':
    d, S = load(open(sys.argv[1], 'rb').read())
    for i in range(*(int(x) for x in sys.argv[2:4]) if len(sys.argv) > 3 else (len(S),)): print(i, S[i].decode('cp932', 'replace'))
