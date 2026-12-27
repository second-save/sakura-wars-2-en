"""Index of the unpacked picture data of Sakura 2: blobs() -> [(disc file, member offset or None = whole file, packed?, bytes)], cached in work/idx2.pkl"""
import glob, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIPF = ('SK0', 'SK1', 'EV', 'SPC', 'KAO', 'FNT', 'M9', 'KB', 'TB_')


def member(d, o):
    try:
        return s8c.unpack(d[o:o + 1200000]) if s8c.head(d[o:o + 64]) else None
    except (IndexError, ValueError, AssertionError, TypeError):
        return None


def blobs():
    p = ROOT + '/work/idx2.pkl'
    if os.path.exists(p):
        return pickle.load(open(p, 'rb'))
    out, seen = [], set()
    for f in sorted(glob.glob(ROOT + '/work/s2d?/**/*.*', recursive=True)):
        n = f.split('/work/')[1][5:]; b = os.path.basename(f)
        if b.startswith(SKIPF) and not b.endswith('.ALL') or b in ('NBGFILE1.ALL',) or not os.path.isfile(f) or os.path.getsize(f) > 12e6 or b.endswith(('.SFD', '.MES', '.AFS', '.ADX')):
            continue
        d = open(f, 'rb').read(); k = (n, hash(d))
        if k in seen:
            continue
        seen.add(k); u = member(d, 0) if not b.endswith('.ALL') else None
        out.append((n, None, u is not None, u if u is not None else d))
        if b.endswith('.ALL'):
            for o in range(0, len(d), 2048):
                u = member(d, o)
                if u and len(u) > 512:
                    out.append((n, o, True, u))
    pickle.dump(out, open(p, 'wb')); return out


if __name__ == '__main__':
    b = blobs(); print(len(b), sum(len(x[3]) for x in b) >> 20, 'MB')
