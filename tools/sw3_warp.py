"""Test disc on which New Game starts another scene (clone of build/sw3/DISC or build/sw4/s4 in build/warp3; only for QA): sw3_warp.py s3d1|s4 S0203 | MGTEST | EBG_VIEWER ... | G05 (a battle)
The directory entry of the disc's first script is named S0101.SBX and points to the wanted script."""
import glob, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Gdi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

src, what = sys.argv[1:3]; out = ROOT + '/build/warp3'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
for f in glob.glob('%s/build/sw%s/%s/*' % (ROOT, src[1], src)): subprocess.check_call(['cp', '-c', f, out])
g = Gdi(out + '/disc.gdi')
if what[0] == 'G':                      # the battle's entry in the table of modes (64 bytes each) replaces the entry 'Adv Main (game)'
    b = bytearray(g.read('1ST_READ.BIN')); B = 0x8c010000
    entry = lambda name: b.index(struct.pack('<I', B + b.index(name))) - 0x38
    a, c = entry(b'  Slg Main(%s)' % what.encode()), entry(b'  Adv Main (game)'); b[c:c + 64] = b[a:a + 64]
    g.write_at(g.files['1ST_READ.BIN'][0], bytes(b)); print('New Game on', src, 'starts battle', what); sys.exit()
S = {os.path.basename(n)[:-4]: v for n, v in g.files.items() if n.endswith(('.SBX', '.SBN'))}
first = min(n for n in S if n[0] == 'S' and n[1:].isdigit()); lba, size, _ = S[what]; s, o = divmod(S[first][2], 2048); d = bytearray(g.sectors(s, 1))
assert d[o + 33:o + 38] == first.encode(), d[o:o + 48]
struct.pack_into('<I', d, o + 2, lba); struct.pack_into('>I', d, o + 6, lba); struct.pack_into('<I', d, o + 10, size); struct.pack_into('>I', d, o + 14, size); d[o + 33:o + 38] = b'S0101' if src[1] == '3' else first.encode()
g.write_at(s, d); print('New Game on', src, 'starts', what)
