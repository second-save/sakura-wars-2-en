"""Sakura 2 script database: text/sw2/units.json, list of {id, spk, form, jp} ('$$' = new line, tags below); id = file:number of the first use.
A unit is one (Japanese text, speaker) pair; key() of a record finds its unit, so repeated lines are translated once.
form: dlg = free wrap in the box; choice = one line per option line; label = one short line (names, commands)."""
import collections, glob, json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8c, sw2_text as T
from sw1_db import JP, norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPK = dict(enumerate('Ogami Sakura Sumire Maria Kanna Iris Kohran Orihime Leni Yoneda Kayama Kasumi Yuri Tsubaki Kaede Saki Kyogoku Oni-O Kongo Kasha Tsuchigumo '
                     'Mokujiki Suiko Tsubomi Onohiko Kotosuke Kikunojo Yamaguchi Tadayoshi Ogata Wakana Shigeki Hinako Robert Marguerite Percy Carino'.split()))
SPK.update({57: 'Ogami', 38: 'Takeshi', 39: 'Miyata', 42: 'soldier', 43: "Yoichiro's father", 44: 'Yoichiro', 45: 'thug', 47: 'dog', 48: 'tourist', 49: 'tourist',
            50: 'old man', 51: 'newsreader', 53: 'fortune teller', 54: 'old woman', 56: 'soldier', 58: 'Orihime', 59: 'Leni', 61: 'Sakura', 62: 'Sumire', 64: 'Kanna',
            65: 'Iris', 66: 'Kohran', 67: 'Orihime', 68: 'Leni', 69: 'Kaede', 71: 'Kohran', 72: 'Kohran', 73: 'Leni', 90: 'quiz host', 94: 'Ogami'})
SKIP = {'SK0307'}                      # developers' cast test
CTL = {0xfffc: 's', 0xfffb: 'w', 0xfffa: 'page', 0xfffd: 'page'}     # speed n, wait n, wait n + new page, new page

OPT = {0x200: (5, 3), 0x201: (4, 3), 0x202: (8, 6), 0x208: (4, 3)}      # choice commands: arguments, options


def text(u):
    """units -> string with $$ and {tags}"""
    out, i = [], 0
    while i < len(u):
        x = u[i]; i += 1
        if x == T.NL:
            out.append('$$')
        elif x in CTL and x != 0xfffd:
            out.append('{%s%d}' % (CTL[x], u[i] if i < len(u) else 0)); i += 1
        elif x == 0xfffd:
            out.append('{page}')
        else:
            out.append(struct.pack('>H', x).decode('cp932', 'replace') if x >= 0x8000 else '\ufffd')
    return ''.join(out)


def commands(d):
    H = struct.unpack_from('<6I', d); o = H[5] if H[5] < H[2] else H[0]; w = struct.unpack_from('<%dH' % ((H[2] - o) // 2), d, o); c = []        # tiny scripts end before 0x580
    for x in w:
        if x == 0x7ffe:
            yield c; c = []
        else:
            c.append(x)


def adv(d):
    """unpacked SK file -> [(number, Japanese, speaker, form)] in script order"""
    H, L = T.parse(d); spk, form, order, cur = {}, {}, {}, None
    for n, c in enumerate(commands(d)):
        for k, x in enumerate(c):
            if x == 0x102 and k >= 3:
                cur = c[k - 3] & 0xfff
            elif x == 0x103 and k >= 2:
                t = c[k - 2] & 0xfff; spk.setdefault(t, SPK.get(cur, '?' if cur is None else 'other%d' % cur)); order.setdefault(t, n)
            elif x in OPT and k >= OPT[x][0]:           # timer or window, options (0 = none), mode; 0202: the options after hesitating follow
                for y in c[k - OPT[x][0] + 1:k][:OPT[x][1]]:
                    form.setdefault(y & 0xfff, 'choice'); order.setdefault(y & 0xfff, n)
            elif x == 0xffc and k:
                spk.setdefault(c[k - 1] & 0xfff, 'item')
    out, last = [], -1
    for i, u in enumerate(L, 1):
        s = text(u); f = 'dlg' if spk.get(i) not in (None, 'item') else form.get(i)
        if f is None:
            f = 'dlg' if spk.get(i) == 'item' or '$$' in s or re.search('[。！？…〓∈]', s) else 'label'
        last = order.get(i, last)
        out.append((last, i, s, 'choice' if f == 'choice' else spk.get(i, '?'), f))
    return [r[1:] for r in sorted(out, key=lambda r: r[:2])]


def mes(d):
    """battle message file -> [(number, offset, face|voice word pair, unit list)]; [] for the files of another kind"""
    if len(d) < 8 or not 0 < (n := struct.unpack_from('>I', d)[0]) < 2000:
        return []
    out = []
    for i, o in enumerate(struct.unpack_from('>%dI' % n, d, 4)):
        e = o + 4
        while d[e:e + 2] != b'\xff\xff':
            e += 2
        out.append((i, o, d[o:o + 4], list(struct.unpack_from('<%dH' % ((e - o - 4) // 2), d, o + 4))))
    return out


def files():
    """(name, kind, raw content) of every text file, once per different content"""
    seen = set()
    for pat, kind in (('SAKURA1/SK*.CMP', 'adv'), ('SAKURA2/SYS[0-9]*.MES', 'mes'), ('SAKURA2/EV*.MES', 'mes'), ('SAKURA2/STNSYS*.MES', 'mes'), ('SAKURA2/M5[1-4]LOW.CMP', 'low'), ('SAKURA2/M92LOW.CMP', 'low')):       # the last three: the exercise battles
        for p in sorted(glob.glob(ROOT + '/work/s2d?/' + pat), key=os.path.basename):
            raw = open(p, 'rb').read(); n = os.path.basename(p)[:-4]
            if (n, raw) in seen or n in SKIP or (kind == 'adv' and not s8c.unpack(raw)):
                continue
            seen.add((n, raw)); yield n, kind, raw


def records(kind, raw):
    if kind == 'adv':
        return adv(s8c.unpack(raw))
    if kind == 'low': raw = s8c.unpack(raw)
    return [(i, text(u), SPK.get(h[0] >> 2, 'other%d' % (h[0] >> 2)), 'dlg') for i, o, h, u in mes(raw)]


def translatable(s):
    return bool(JP.search(re.sub(r'\{.*?\}', '', s))) and '\ufffd' not in s and not s.startswith('…「」')


def collect():
    units, seen, ids = [], set(), collections.Counter()
    for f, kind, raw in files():
        for i, s, spk, form in records(kind, raw):
            if translatable(s) and (s, spk) not in seen:
                seen.add((s, spk)); k = '%s:%d' % (f, i); ids[k] += 1
                u = dict(id=k + ('.%d' % ids[k] if ids[k] > 1 else ''), spk=spk, form=form, jp=s)
                if form == 'label':
                    u['px'] = min(424, 28 * len(s) + 60)
                units.append(u)
    # a line of unknown speaker that exists word for word with a known one takes that line's English
    known, first = {}, {}
    for u in units:
        if u['spk'] not in ('?', 'item', 'choice'):
            known.setdefault(norm(u['jp']), u['id'])
    for u in units:
        k = norm(u['jp'])
        if u['spk'] == '?' and first.setdefault(k, known.get(k, u['id'])) != u['id']:
            u['same'] = first[k]
    return units


if __name__ == '__main__':
    u = collect(); os.makedirs(ROOT + '/text/sw2', exist_ok=True)
    json.dump(u, open(ROOT + '/text/sw2/units.json', 'w'), ensure_ascii=False, indent=0)
    v = [x for x in u if 'same' not in x]
    print(len(u), 'units', len(v), 'to translate', sum(len(x['jp'].replace('$$', '')) for x in v), 'chars')
    print(collections.Counter(x['spk'] for x in v).most_common(60)); print(collections.Counter(x['form'] for x in v))
    print([x['jp'] for x in v if x['form'] == 'label'][::25]); print([x['jp'] for x in v if '{' in x['jp']][::40])
    print(sorted(collections.Counter(ch for x in v for ch in re.sub(r'\{.*?\}', '', x['jp']) if not re.match('[ぁ-んァ-ヶー一-龠$々Ａ-Ｚａ-ｚ０-９]', ch)).items(), key=lambda x: -x[1]))
