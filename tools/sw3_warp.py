"""Test disc on which New Game starts another scene (clone of build/sw3/DISC or build/sw4/s4 in build/warp3; only for QA): sw3_warp.py s3d1|s4 S0203 | MGTEST | EBG_VIEWER ... | G05 (a battle)
The directory entry of the disc's first script is named S0101.SBX and points to the wanted script."""
import glob, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Gdi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def hook(b, what):
    """patches the program b: the routine that asks for a mode (r4) turns 'Adv Main (game)' into a battle (G05) or mode number (#25); returns {offset: new bytes}"""
    B = 0x8c010000; row = lambda n: b.index(struct.pack('<I', B + b.index(n))) - 0x38; t0 = row(b'  Sequence Ctrl'); num = lambda n: (row(n) - t0) // 64
    game, to = num(b'  Adv Main (game)'), int(what[1:]) if what[0] == '#' else num(b'  Slg Main(%s)' % what.encode())
    f = b.index(struct.pack('<I', B + t0)) + 0x30; assert b[f:f + 12] == bytes.fromhex('436502d402d02b4009000000'), b[f:f + 12].hex()
    t = '越前浩介'.encode('cp932'); s = b.index(t if t in b else b'ACLoadFile alloc failed.') + 3 & ~3          # room: a test text, or error messages
    P = {s: struct.pack('<10H', 0x6043, 0x8800 | game, 0x8b00, 0xe400 | to, 0x6543, 0xd402, 0xd002, 0x402b, 9, 9) + b[f + 12:f + 20], f: struct.pack('<4HI', 0xd001, 0x402b, 9, 9, B + s)}
    if what[0] == 'G': n = b.index(bytes.fromhex('02c708f59df402d02b400900c3f5683f')) - 12; assert b[n:n + 2] == b'\x01\xd0'; P[n] = struct.pack('<3H', 0xe000 | int(what[1:]) - 1, 11, 9)          # "which battle"
    for a, c in P.items(): b[a:a + len(c)] = c
    return P


src, what = sys.argv[1:3]; out = ROOT + '/build/warp3'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
if '--jp' in sys.argv: import ex; frm = os.path.dirname(ex.disc(src))          # the untouched disc, to compare
else: frm = '%s/build/sw%s/%s' % (ROOT, src[1], src)
for f in glob.glob(glob.escape(frm) + '/*'): subprocess.check_call(['cp', '-c', f, out + ('/disc.gdi' if f.endswith('.gdi') else '')]); os.chmod(out + '/' + ('disc.gdi' if f.endswith('.gdi') else os.path.basename(f)), 0o644)
g = Gdi(out + '/disc.gdi')
if what[0] == 'G' or what[0] == '#':     # a battle, or a number in the table of modes: see hook()
    b = bytearray(g.read('1ST_READ.BIN')); hook(b, what); g.write_at(g.files['1ST_READ.BIN'][0], bytes(b)); print('New Game on', src, 'starts', what); sys.exit()
S = {os.path.basename(n)[:-4]: v for n, v in g.files.items() if n.endswith(('.SBX', '.SBN'))}
first = min(n for n in S if n[0] == 'S' and n[1:].isdigit()); lba, size, _ = S[what]; s, o = divmod(S[first][2], 2048); d = bytearray(g.sectors(s, 1))
assert d[o + 33:o + 38] == first.encode(), d[o:o + 48]
struct.pack_into('<I', d, o + 2, lba); struct.pack_into('>I', d, o + 6, lba); struct.pack_into('<I', d, o + 10, size); struct.pack_into('>I', d, o + 14, size); d[o + 33:o + 38] = b'S0101' if src[1] == '3' else first.encode()
g.write_at(s, d); print('New Game on', src, 'starts', what)
