"""Sakura 1 script database. Writes text/sw1/units.json (list of {id, spk, form, jp}); id = file:hexid of the first use.
A unit is one (Japanese text, speaker) pair; key() finds the unit of any record, so repeated lines are translated once.
form: dlg = 3 lines of 480 px, free wrap; choice = one option per line, line count fixed."""
import glob, json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pfs, sw1_text
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JP = re.compile('[ぁ-んァ-ヶ一-龠々〓∈…‥〜！？ー]|[Ａ-Ｚａ-ｚ０-９]')
SPK = [(0, 0, 'system'), (1, 0x12, 'Ogami'), (0x13, 0x3f, 'Sakura'), (0x40, 0x63, 'Sumire'), (0x64, 0x7b, 'Maria'),
       (0x7f, 0x90, 'Kanna'), (0x91, 0xc5, 'Iris'), (0xc7, 0xde, 'Kohran'), (0xe2, 0xed, 'Yoneda'), (0xee, 0xfb, 'Ayame'),
       (0xfe, 0x102, 'Tenkai'), (0x103, 0x10d, 'Satan (Aoi)'), (0x10e, 0x112, 'Miroku'), (0x113, 0x117, 'Setsuna'),
       (0x118, 0x11b, 'Rasetsu'), (0x11e, 0x123, 'Ayame (demon)'), (0x133, 0x133, 'Archangel Michael'),
       (0x134, 0x139, 'Tsubaki'), (0x13a, 0x13f, 'Kasumi'), (0x140, 0x147, 'Yuri'), (0x148, 0x14a, 'Hanakoji')]


def who(face):
    for a, b, n in SPK:
        if face is not None and a <= face <= b:
            return n
    return '?'


def adv(tbl, script):
    """Records of one ADV table with speaker and form: [(id, off, jp, tail, spk, form)], lip blob"""
    recs, lip = sw1_text.parse(tbl)
    w = struct.unpack('>%dH' % (len(script) // 2), script[:len(script) // 2 * 2])
    ids = {r[0] for r in recs}
    spk, form, order, cur = {}, {}, {}, None
    for i in range(2, len(w)):
        if w[i - 1] != 0x8000:
            continue
        op = w[i - 2]
        if op == 0x2b:
            cur = w[i]
        elif w[i] in ids and w[i] > 0x700:
            if op == 0x22:
                spk.setdefault(w[i], who(cur)); order.setdefault(w[i], i)
            elif op in (0x17, 0x2e):
                form.setdefault(w[i], 'choice'); order.setdefault(w[i], i); spk.setdefault(w[i], 'choice')
    out = []
    for id_, o, t, tail in recs:
        s = t.decode('cp932', 'replace')
        ln = s.split('$$')
        if len(ln) > 2 and ln[0].isdigit() and ln[1].isdigit():
            form[id_] = 'choice'
        if id_ not in form and id_ < 0xc350 and (len(ln) > 1 and (ln[0].isdigit() or ln[-1].endswith('行く')) or s in LABELS):
            form[id_] = 'choice'
        f = form.get(id_, 'dlg')
        out.append((id_, o, s, tail, 'choice' if f == 'choice' else spk.get(id_, '?'), f))
    return out, lip, order


LABELS = {'紅蘭', '紅蘭と行く', 'アイリス$$紅蘭'}


def translatable(s):
    return bool(JP.search(s)) and '\ufffd' not in s


def collect(disc='s1d1'):
    units, seen, ids = [], {}, {}
    a = pfs.members(open(os.path.join(ROOT, 'work', disc, 'SAKURA1/ADVMACRO.PFS'), 'rb').read())
    b = pfs.members(open(os.path.join(ROOT, 'work', disc, 'SAKURA2/SLGMAP.PFS'), 'rb').read())
    files = [(n[:-7], adv(a[n], a[n.replace('tbl', '')])) for n in a if n.endswith('tbl.bin')]
    for n in b:
        if re.fullmatch(r'm\d\dmes.bin', n):
            r, lip = sw1_text.parse(b[n])
            files.append((n[:3], ([(i, o, t.decode('cp932', 'replace'), l, 'battle', 'dlg') for i, o, t, l in r], lip, {})))
    for f, (recs, lip, order) in files:
        for id_, o, s, tail, spk, form in sorted(recs, key=lambda r: (order.get(r[0], -1), r[0])):
            if translatable(s) and (s, spk) not in seen:
                seen[s, spk] = 1
                k = '%s:%04x' % (f, id_); ids[k] = ids.get(k, 0) + 1
                units.append(dict(id=k + ('.%d' % ids[k] if ids[k] > 1 else ''), spk=spk, form=form, jp=s))
    # a line of unknown speaker that exists word for word with a known one takes that line's English
    known = {}
    for u in units:
        if u['spk'] != '?':
            known.setdefault(norm(u['jp']), u['id'])
    first = {}
    for u in units:
        k = norm(u['jp'])
        if u['spk'] == '?' and first.setdefault(k, known.get(k, u['id'])) != u['id']:
            u['same'] = first[k]
    return units


def norm(s):
    return re.sub(r'[\s\u3000]|\$\$', '', s)


if __name__ == '__main__':
    import collections
    u = collect()
    os.makedirs(ROOT + '/text/sw1', exist_ok=True)
    json.dump(u, open(ROOT + '/text/sw1/units.json', 'w'), ensure_ascii=False, indent=0)
    print(len(u), 'units', sum(len(x['jp'].replace('$$', '')) for x in u), 'chars')
    print(collections.Counter(x['spk'] for x in u).most_common(40))
    print([x['jp'] for x in u if x['form'] == 'choice'][::60])
    c = collections.Counter(ch for x in u for ch in x['jp'] if not re.match('[ぁ-んァ-ヶー一-龠$々Ａ-Ｚａ-ｚ０-９]', ch))
    print(c)
