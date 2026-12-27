"""Shift-JIS Japanese still on the built Sakura 2 discs, packed members included. sw2_left.py [s2d1 ..]: count per file and place, with an example"""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c
from gdi import Gdi
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = re.compile(rb'(?:[\x81-\x83\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|//|[0-9A-Za-z])+')
KANA = re.compile('[ぁ-ん]')


def japanese(b):
    """strings of 5 or more characters with a third of them hiragana, no rare kanji mix (pictures give random ones)"""
    for m in RUN.finditer(b):
        if len(m[0]) < 10: continue
        try: s = m[0].decode('cp932')
        except UnicodeDecodeError: continue
        if len(s) >= 5 and 3 * len(KANA.findall(s)) >= len(s) and len(set(s)) > 4: yield m.start(), s


def look(a):
    disc, f = a; b = Gdi('%s/build/sw2/%s/disc.gdi' % (ROOT, disc)).read(f); C = collections.OrderedDict()
    places = [('', b)]
    for o in range(0, len(b), 2048):
        h = s8c.head(b[o:o + 16]) if len(b) - o >= 16 else None
        if h and 64 < h[1] < 0x400000:
            try: places.append(('@%x' % o, s8c.unpack(b[o:])))
            except IndexError: pass
    for p, d in places:
        L = list(japanese(d))
        if L: C[p] = len(L), hex(L[0][0]), L[0][1][:30], L[-1][1][:30]
    return disc, f, C


if __name__ == '__main__':
    J = [(d, f) for d in sys.argv[1:] or ('s2d1', 's2d2', 's2d3') for f in Gdi('%s/build/sw2/%s/disc.gdi' % (ROOT, d)).files if not re.search(r'\.(SFD|AFS|ADX|MPB|MSB|JPG|OSB|MLT|DRV)$', f) and not f.startswith('DPSS')]
    seen = set()
    with ProcessPoolExecutor(6) as ex:
        for d, f, C in ex.map(look, J, chunksize=8):
            for p, v in C.items():
                if (f, p, v) not in seen: seen.add((f, p, v)); print(d, f + p, *v)
