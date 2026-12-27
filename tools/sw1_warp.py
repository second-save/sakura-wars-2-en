"""Test disc that starts somewhere else (clone of build/sw1/DISC in build/warp; only for QA):
sw1_warp.py DISC SCENE     the first scene (0100) is SCENE's script; works with a state taken at the Program menu
sw1_warp.py DISC SCENE end the first scene jumps to SCENE, which only starts its battle; same state
sw1_warp.py DISC SCENE over  the first scene jumps to SCENE, which ends at once (1004: staff roll)
sw1_warp.py DISC mN[,gN..] the first scene only plays these movies (m) and minigames (g)"""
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
if scene == 'boot':        # disc for progstate.sh: a scene of the other disc never asks for a swap
    at = g.files['1ST_READ.BIN'][0] + 0x1f168 // 2048; b = bytearray(g.sectors(at, 1))
    assert b[0x168:0x16a] == b'\x2a\x89'; b[0x168:0x16a] = b'\x2a\xa0'; g.write_at(at, bytes(b))     # bt -> bra
elif scene[0] in 'mg':
    c = [w for m in scene.split(',') for w in ({'m': 0x19, 'g': 0x0c}[m[0]], 0x8000, int(m[1:]))] + [6]
    t = lba + ent[at['0100.bin']][1]; b = struct.pack('>%dH' % len(c), *c)
    g.write_at(t, b + g.sectors(t, 1)[len(b):])
elif len(sys.argv) > 3:
    # script commands: 05 = go to scene (decimal id), 1f = battle of this scene (09 = save screen, next scene), 06 = end
    for n, c in (('0100.bin', (5, 0x8000, int(scene), 6)), (scene + '.bin', (6, 6, 6, 6) if sys.argv[3] == 'over' else (0x1f, 0x8000, 1, 6))):
        t = lba + ent[at[n]][1]
        g.write_at(t, struct.pack('>4H', *c) + g.sectors(t, 1)[8:])
else:
    h = bytearray(g.sectors(lba, 4))
    for a, b in (('0100.bin', scene + '.bin'), ('0100tbl.bin', scene + 'tbl.bin')):
        struct.pack_into('>II', h, 16 + 24 * at[a] + 16, *ent[at[b]][1:])
    g.write_at(lba, bytes(h))
