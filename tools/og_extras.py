"""Test disc with everything in Extras open (clone of build/og/KEY in build/warpog; only for QA): og_extras.py og1|og2 [end|end2] (credits in place of Edit Movies)"""
import glob, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Gdi
import og_engine
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = 0x8c010000
key = sys.argv[1]; out = ROOT + '/build/warpog'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
for f in glob.glob('%s/build/og/%s/*' % (ROOT, key)): subprocess.check_call(['cp', '-c', f, out])
g = Gdi(out + '/disc.gdi'); b = bytearray(g.read('1ST_READ.BIN'))
cave = og_engine.TABLE + 128; cave += -cave % 4; at = 0x8c02114c - B; old = struct.unpack_from('<I', b, at)[0]
assert all(c < 128 for c in b[cave - B:cave - B + 40]), 'no text here'
# the book's opening routine asks for memory first: set the flags 0x8c1e9e24 + 66h..13eh ("seen"), then go on
code = struct.pack('<12H', 0xd005, 0xe16d, 0xe201, 0x2021, 0x7002, 0x4110, 0x8bfb, 0xd003, 0x402b, 9, 9, 9) + struct.pack('<2I', 0x8c1e9e24 + 0x66, old)
b[cave - B:cave - B + len(code)] = code; struct.pack_into('<I', b, at, cave)
if len(sys.argv) > 2: struct.pack_into('<I', b, 0x8c01fb98 - B, {'end': 0x8c027cca, 'end2': 0x8c02a928}[sys.argv[2]])
g.write_at(g.files['1ST_READ.BIN'][0], bytes(b)); print('build/warpog: extras open')
