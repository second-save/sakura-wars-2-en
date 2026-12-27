"""English Kinematron: kn_build.py -> build/kn/kn/disc.gdi. Texts text/kn/exe.tsv (address(es), Japanese, English), pictures tools/kn_art_*.py."""
import glob, importlib, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BASE = 0x8c010000
raw = lambda t: re.sub(r'\\([nt])', lambda m: {'n': '\n', 't': '\t'}[m[1]], t).encode('cp932')


def texts(b):
    """puts the English strings where the Japanese ones were, wherever there is room, and moves the pointers"""
    L = []; room = []
    for l in open(ROOT + '/text/kn/exe.tsv', encoding='utf8'):
        if l[0] == '#': continue
        a, j, e = l.rstrip('\n').split('\t'); j = raw(j)
        for x in a.split(','):
            x = int(x, 16); assert b[x:x + len(j) + 1] == j + b'\0', (hex(x), b[x:x + len(j) + 1], j)
            if not e: continue
            p = [m.start() for m in re.finditer(re.escape(struct.pack('<I', BASE + x)), b) if m.start() % 4 == 0]; end = x + (len(j) + 4 & ~3)
            while any(b[x + len(j):end]): end -= 1           # another text follows without a gap
            assert p, hex(x); L.append((p, raw(e) + b'\0', x)); room.append([x, end])
    room.sort(); M = []
    for r in room:
        if M and M[-1][1] == r[0]: M[-1][1] = r[1]
        else: M.append(list(r))
    for x, end in M: b[x:end] = bytes(end - x)
    at = {}
    for p, e, x in sorted(L, key=lambda t: -len(t[1])):
        if e not in at:
            fit = [r for r in M if r[1] - r[0] >= len(e)]
            if not fit: raise ValueError('no room for %r; left %d' % (e, sum(r[1] - r[0] for r in M)))
            r = min(fit, key=lambda r: r[1] - r[0]); at[e] = r[0]; b[r[0]:r[0] + len(e)] = e; r[0] += len(e) + 3 & ~3
        for q in p: b[q:q + 4] = struct.pack('<I', BASE + at[e])
    print(len(L), 'texts, room left', sum(r[1] - r[0] for r in M))


if __name__ == '__main__':
    D = disc.Disc('kn', ROOT + '/build/kn/kn'); b = bytearray(D.read('1ST_READ.BIN')); texts(b); D.replace('1ST_READ.BIN', bytes(b))
    for m in sorted(glob.glob(ROOT + '/tools/kn_art_*.py')):
        for f, d in importlib.import_module(os.path.basename(m)[:-3]).pictures(D.read).items(): D.replace(f, d)
    print('kn done')
