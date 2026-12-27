"""List the Japanese strings of a Sakura executable: exe_strings.py EXE START -> offset<TAB>slot bytes<TAB>pointer count<TAB>text"""
import re, struct, sys
BASE = 0x8c010000
JP = re.compile('[ぁ-んァ-ヶ一-龠ｦ-ﾟ]|[Ａ-Ｚａ-ｚ０-９]')


def scan(d, start):
    refs = {}
    for o in range(0, len(d) - 3, 4):
        v = struct.unpack_from('<I', d, o)[0] - BASE
        if start <= v < len(d):
            refs.setdefault(v, []).append(o)
    out, i = [], start
    while i < len(d):
        if not d[i]:
            i += 1; continue
        e = d.find(b'\0', i)
        e = len(d) if e < 0 else e
        try:
            s = d[i:e].decode('cp932')
        except UnicodeDecodeError:
            s = ''
        if len(s) > 0 and JP.search(s) and all(c >= ' ' or c in '\n\r\t\b\x07' for c in s) and (i in refs or i % 4 == 0 or len(s) > 2):
            n = e
            while n < len(d) and not d[n]:
                n += 1
            out.append((i, n - i, refs.get(i, []), s))
        i = e
    return out


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    for i, n, r, s in scan(d, int(sys.argv[2], 16)):
        print('%x\t%d\t%d\t%s' % (i, n, len(r), s.encode('unicode_escape').decode() if 0 else s.replace('\\', '\\\\').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t').replace('\b', '\\b').replace('\x07', '\\a')))
