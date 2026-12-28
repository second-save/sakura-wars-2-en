"""Functions of a Sakura 3/4 script, readable: sw3_func.py DISC.gdi SCRIPT [NAME..] ; no name = the list. #n = number or string n, vN = variable read, VN = variable written, ';' = end of a command, last word = the command.
Table: 16 bytes each from 24: string number of the name, variables, their count, code (both offsets count from the row itself)."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sw3_db


def table(d): n, = struct.unpack_from('<I', d, 16); R = [struct.unpack_from('<4I', d, 24 + 16 * i) for i in range(n)]; return [(a, l and l + 24 + 16 * i, k, c + 24 + 16 * i) for i, (a, l, k, c) in enumerate(R)]


def code(d, F, i):
    c = F[i][3]; e = min([x for f in F for x in (f[1], f[3]) if x > c] + [struct.unpack_from('<I', d, 4)[0]]); return struct.unpack_from('<%dH' % ((e - c) // 2), d, c)


def show(w, S):
    out, cur, k = [], [], 0
    while k < len(w):
        x = w[k]; k += 1
        if x == 0x10 and k + 1 < len(w): n = w[k] | w[k + 1] << 16; cur.append('#%d' % n + ('"%s"' % S[n].decode('cp932', 'replace')[:24] if n < len(S) else '')); k += 2
        elif x == 1: out.append(' '.join(cur)); cur = []
        else: cur.append({8: str(x & 0x7ff), 11: 'v%x' % (x & 0xfff), 15: 'V%x' % (x & 0xfff)}.get(x >> 12, '%x' % x))
    return ' ; '.join(out + [' '.join(cur)])


if __name__ == '__main__':
    from gdi import Gdi
    g = Gdi(sys.argv[1]); d, S = sw3_db.load(g.read(next(f for f in g.files if os.path.basename(f)[:-4] == sys.argv[2]))); F = table(d); N = [S[f[0]].decode('cp932', 'replace') for f in F]
    if len(sys.argv) < 4: print(' '.join(N))
    for n in sys.argv[3:]: print('==', n, show(code(d, F, N.index(n)), S))
