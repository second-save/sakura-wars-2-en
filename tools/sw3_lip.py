"""Sakura 3 and 4 (four files): LIPSYNCn.LIP = text and mouth movements of the voiced lines. The game shows this text, not the script's.
'ALPD', size, count, then count x (voice, offset of the text, offset of the mouth nibbles), offsets from byte 8;
after it POF0 (where the pointers are: the table keeps its place, so it stays) and EOFC."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sw3_db
ROOM = 0x577fc                          # what the program sets aside for the file (Sakura 3: 4 bytes more)


def load(d):
    assert d[:4] == b'ALPD'; n, = struct.unpack_from('<I', d, 8); return [struct.unpack_from('<3I', d, 12 + 12 * i) for i in range(n)]


def text(d, o): return d[o:d.index(b'\0', o)]


def voices(raw):
    """script -> [(voice, string number)]: number of the string, number of the voice, 1200 = message with voice"""
    d = sw3_db.body(raw)[0]
    if d[:4] != sw3_db.MAGIC: return []
    at, = struct.unpack_from('<I', d, 4); w = struct.unpack_from('<%dH' % ((at - 24) // 2), d, 24); out = []

    def number(i):                      # the number that ends before word i: 8000|n (n < 800) or 10, low, high -> (number, its place)
        if w[i - 3] == 0x10 and w[i - 1] < 0x100: return w[i - 2] | w[i - 1] << 16, i - 3
        return (w[i - 1] & 0x7fff, i - 1) if w[i - 1] >> 11 == 0x10 else (None, i)
    for i in range(6, len(w)):
        if w[i] == 0x1200:
            v, j = number(i); s = number(j)[0]
            if v and s is not None: out.append((v, s))
    return out


def half(b):
    """full-width letters -> one byte each (the text parser takes both), or the file outgrows ROOM"""
    out, i = bytearray(), 0
    while i < len(b):
        c = b[i:i + 2]
        if c[0] == 0x82 and 0x60 <= c[1] <= 0x79: out.append(c[1] - 0x60 + 65); i += 2
        elif c[0] == 0x82 and 0x81 <= c[1] <= 0x9a: out.append(c[1] - 0x81 + 97); i += 2
        else: n = 2 if 0x81 <= c[0] <= 0x9f or c[0] >= 0xe0 else 1; out += b[i:i + n]; i += n
    return bytes(out)


def squeeze(b):
    """English: blanks, commas and full stops in one byte (` is a blank for the parser, sw3_exe.ascii)"""
    one = {b'\x81\x40': b'`', b'\x81\x43': b',', b'\x81\x44': b'.'}
    out, i = bytearray(), 0
    while i < len(b):
        n = 2 if 0x81 <= b[i] <= 0x9f or b[i] >= 0xe0 else 1; c = b[i:i + n]; out += one.get(c, c); i += n
    return bytes(out)


def norm(b):
    """the same sentence is written with other signs here and there: signs and line breaks don't count"""
    return ''.join(c for c in b.decode('cp932', 'replace') if c.isalnum() or c == 'ー') or b


def patch(d, scripts, own={}, blank=False):
    """scripts = [(original script, new script)]; every voiced text that belongs to a translated message is replaced; own = {voice: text} for the others and where the script has only the first letter or other words (work: compare the two); blank = one-byte blanks, for room"""
    E = {}
    for old, new in scripts:
        a, b = sw3_db.load(old)[1], sw3_db.load(new)[1]
        for v, s in voices(old):
            if s < len(a) and a[s]: E.setdefault((v, norm(a[s])), b[s]); E.setdefault(v, b[s])
        for x, y in zip(a, b): E.setdefault(norm(x), y)
    size, = struct.unpack_from('<I', d, 4); T = load(d); d, tail = d[8:8 + size], d[8 + size:]
    out, body, left, at = [], bytearray(), [], {}; base = 4 + 12 * len(T); ends = sorted([x for _, a, b in T for x in (a, b)] + [len(d)])
    for v, a, b in T:
        t = text(d, a); e = own.get(v) or E.get((v, norm(t))) or E.get(norm(t)) or E.get(v)
        if e is None: left.append((v, t)); e = t
        else: e = half(e)
        if blank: e = squeeze(e)
        lip = d[b:next(x for x in ends if x > b)]
        for x in (e + b'\0', lip):
            if x not in at: at[x] = base + len(body); body += x                # equal texts and equal movements are stored once
        out.append((v, at[e + b'\0'], at[lip]))
    new = d[:4] + b''.join(struct.pack('<3I', *x) for x in out) + body; new += b'@' * (-len(new) % 4)
    new = b'ALPD' + struct.pack('<I', len(new)) + new + tail; assert len(new) <= ROOM, len(new); return new, left
