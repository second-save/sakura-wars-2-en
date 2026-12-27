"""Test disc on which New Game starts another scene (clone of build/sw3/DISC in build/warp3; only for QA): sw3_warp.py s3d1 S0203 | MGTEST | EBG_VIEWER ...
The directory entry of the disc's first script is named S0101.SBX and points to the wanted script."""
import glob, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Gdi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

src, what = sys.argv[1:3]; out = ROOT + '/build/warp3'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
for f in glob.glob('%s/build/sw3/%s/*' % (ROOT, src)): subprocess.check_call(['cp', '-c', f, out])
g = Gdi(out + '/disc.gdi'); S = {os.path.basename(n)[:-4]: v for n, v in g.files.items() if n.endswith(('.SBX', '.SBN'))}
first = min(n for n in S if n[0] == 'S' and n[1:].isdigit()); lba, size, _ = S[what]; s, o = divmod(S[first][2], 2048); d = bytearray(g.sectors(s, 1))
assert d[o + 33:o + 38] == first.encode(), d[o:o + 48]
struct.pack_into('<I', d, o + 2, lba); struct.pack_into('>I', d, o + 6, lba); struct.pack_into('<I', d, o + 10, size); struct.pack_into('>I', d, o + 14, size); d[o + 33:o + 38] = b'S0101'
g.write_at(s, d); print('New Game on', src, 'starts', what)
