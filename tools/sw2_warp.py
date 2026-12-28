"""Test disc whose first scene (SK0101) starts a battle or is cut short (clone of build/sw2/DISC in build/warp2; only for QA):
sw2_warp.py DISC bN         battle N at once (0..20)
sw2_warp.py DISC SKeess     scene SKeess of the same disc (disc 1: if its packed script fits in the room of SK0101; discs 2 and 3: the program believes that the first scene is there)
sw2_warp.py DISC code HEX.. any script commands, e.g. c004 c000 0830 7ffe"""
import glob, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c
from gdi import Gdi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def battle(n):
    """the commands of the real script: 0831 (who takes part), 0820 (next step, battle), with everything since 0901 (sound, fades)"""
    for f in sorted(glob.glob(ROOT + '/work/s2d?/SAKURA1/SK[01]*.CMP')):
        b = open(f, 'rb').read(); d = s8c.head(b) and s8c.unpack(b)
        if not d: continue
        H = struct.unpack_from('<3I', d); c = struct.unpack_from('<%dH' % ((H[2] - 0x518) // 2), d, 0x518); who = None
        for i, x in enumerate(c):
            if x == 0x831 and c[i + 1] == 0x7ffe: a = max([k for k in range(i) if c[k] == 0x901] or [i - 8]); who = c[a if i - a < 80 else i - 8:i + 2]
            if x == 0x820 and c[i + 1] == 0x7ffe and c[i - 1] == 0xc000 | n: return list(who + c[i - 2:i + 2])
    raise SystemExit('no script starts battle %d' % n)


src, what, *code = sys.argv[1:]
out = ROOT + '/build/warp2'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
for f in glob.glob('%s/build/sw2/%s/*' % (ROOT, src)): subprocess.check_call(['cp', '-c', f, out])
g = Gdi(out + '/disc.gdi')
if src != 's2d1':                       # the table of the disc of each scene says that the first ones are on this disc; the directory entries of the scene's files are renamed
    assert what[:2] == 'SK'
    for a, b in ((what, 'SK0101'), ('SYNC' + what[2:4], 'SYNC01')):      # scene, lip movements of its episode
        s, o = divmod(g.files['SAKURA1/%s.CMP' % a][2], 2048); d = bytearray(g.sectors(s, 1)); assert d[o + 33:o + 39] == a.encode(), d[o:o + 48]
        d[o + 33:o + 39] = b.encode(); g.write_at(s, d)
    lba = g.files['1_SK2.BIN'][0]; b = bytearray(g.read('1_SK2.BIN')); assert b[0x3c354:0x3c358] == b'\1\0\1\0'; b[0x3c354:0x3c358] = struct.pack('<2H', int(src[3]), int(src[3])); g.write_at(lba, bytes(b)); print('New Game on', src, 'starts', what); sys.exit()
lba, size = g.files['SAKURA1/SK0101.CMP'][:2]; raw = g.read('SAKURA1/SK0101.CMP')
if what[:2] == 'SK':
    new = g.read('SAKURA1/%s.CMP' % what)
else:
    c = [int(x, 16) for x in code] or battle(int(what[1:]))
    d = bytearray(s8c.unpack(raw)); at = struct.unpack_from('<I', d)[0] + 72; struct.pack_into('<%dH' % len(c), d, at, *c); new = s8c.pack(bytes(d), raw)
room = -(-size // 2048) * 2048
assert len(new) <= room, 'too big: %d > %d' % (len(new), room)
g.write_at(lba, new.ljust(room, b'\0')); print(what, 'in SK0101:', len(new), 'of', room)
