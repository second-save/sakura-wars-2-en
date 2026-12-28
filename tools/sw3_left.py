"""Japanese texts still in the programs and modules of a built Sakura 3 or 4 disc: sw3_left.py DISC.gdi [least kana+kanji, 3]. P = something points at it"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Gdi
import sw3_mod
K = re.compile('[ぁ-んァ-ヶ一-龠]')
g = Gdi(sys.argv[1]); least = int(sys.argv[2]) if len(sys.argv) > 2 else 3; base = {'1ST_READ.BIN': 0x8c010000, **sw3_mod.FILES}
for f in sorted(g.files):
    if not f.endswith('.BIN'): continue
    d = g.read(f); b = base.get(f); P = set(struct.unpack('<%dI' % (len(d) // 4), d[:len(d) // 4 * 4]))
    for m in re.finditer(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\xfc]|[\x0a\x20-\x7e]){3,}(?=\0)', d):
        try: t = m.group().decode('cp932')
        except UnicodeDecodeError: continue
        if len(K.findall(t)) >= least and len(K.findall(t)) * 2 >= len(t.strip('\u3000\n ')) - 6: print(f, hex((b or 0) + m.start()), 'P' if b and b + m.start() in P else '-', repr(t[:110]))
