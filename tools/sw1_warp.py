"""Test disc whose first scene (0100) is another one: sw1_warp.py DISC SCENE  -> build/warp/disc.gdi (clone of build/sw1/DISC; only for QA)"""
import glob, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pfs
from gdi import Gdi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src, scene = sys.argv[1:3]
out = ROOT + '/build/warp'
shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
for f in glob.glob('%s/build/sw1/%s/*' % (ROOT, src)):
    subprocess.check_call(['cp', '-c', f, out])
g = Gdi(out + '/disc.gdi')
lba = g.files['SAKURA1/ADVMACRO.PFS'][0]
ent = pfs.read(g.read('SAKURA1/ADVMACRO.PFS'))
at = {n: i for i, (n, _, _) in enumerate(ent)}
h = bytearray(g.sectors(lba, 4))
for a, b in (('0100.bin', scene + '.bin'), ('0100tbl.bin', scene + 'tbl.bin')):
    struct.pack_into('>II', h, 16 + 24 * at[a] + 16, *ent[at[b]][1:])
g.write_at(lba, bytes(h))
