"""Extract files whose path matches REGEX: ex.py DISC_KEY REGEX OUTDIR  (DISC_KEY: s1d1, s2d3, og1, kn, ont, onp ...)"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Gdi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = {'s1': 'sakura-1', 's2': 'sakura-2', 's3': 'sakura-3', 's4': 'sakura-4', 'og': 'sakura-oogami',
        'kn': 'sakura-kinematron', 'ont': 'sakura-online-teito', 'onp': 'skaura-online-paris'}


def disc(key):
    m = re.fullmatch(r'(s\d|og|kn|ont|onp)(?:d?(\d))?', key)
    found = sorted(glob.glob(os.path.join(ROOT, DIRS[m[1]], '**', '*.gdi'), recursive=True))
    return found[int(m[2] or 1) - 1]


if __name__ == '__main__':
    g = Gdi(disc(sys.argv[1]))
    for n in g.files:
        if re.search(sys.argv[2], n):
            p = os.path.join(sys.argv[3], n)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(g.read(n))
