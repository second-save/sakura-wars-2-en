"""Translation batches: split GAME | check GAME BATCH.. | fixes GAME FILE.. (check a review) | apply GAME FILE.. (write it) | stats GAME.   Needs text/GAME/units.json; per-game limits in LIM."""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = 4000                       # Japanese characters per batch
LIM = {'sw1': dict(dlg=(478, 3), choice=(436, 99), brk='$$'),
       'sw2': dict(dlg=(424, 3), choice=(424, 99), label=(424, 1), brk='$$'),
       'sw3m': dict(dlg=(0, 0), brk='\0'),          # overlays of Sakura 3, judged by mod()
       'sw3': dict(dlg=(420, 3), label=(420, 1), brk='//')}      # px per line, lines
LIM['og'] = dict(dlg=(440, 3), label=(440, 1), brk='|')
TAGO = re.compile(r'\{(?:c\d+|f\w+)\}')          # Oogami: colour, command
LIM['sw4'], LIM['sw4m'] = LIM['sw3'], LIM['sw3m']; S3 = 'sw3', 'sw4'             # Sakura 4 has the engine of 3
TAG3 = re.compile(r'@c\d+|%xt\d|%[st]\d+', re.A)         # Sakura 3: colour, values put in by the game
TAG = re.compile(r'\{(?:s|w|page)\d*\}')       # Sakura 2: speed, wait, new page
GAME = 'sw1'
_W = {}
GAIJI = str.maketrans({'〓': '！？', '∈': '！！', '∩': '翔', '∝': '璧', '∃': '爛', '⌒': '冑'})       # own characters in the games' fonts


GAIJI3 = str.maketrans(dict(zip('∋⊆⊇∀⌒∝‰ΞΨεζηθικλμνξοπρστχψωЁ', '薔薇日毆冑璧檄戮洒﨑眞獏澤斎齋當咩邊邉糀廣渕Ⅱ峙啼彷徨屏')) | {'〓': '！？', '∈': '！！'})
GAIJI4 = GAIJI3 | str.maketrans({'∩': '翔', '√': '凛', '≫': '髙', '≪': '濱'})


def width(s):
    if GAME == 'og':
        import sw3_font
        return sw3_font.width(TAGO.sub('', s))
    if GAME in S3:
        import sw3_font
        return sw3_font.width(TAG3.sub(lambda m: '' if m[0][0] == '@' else 'Coquelicot' if m[0][1] == 's' else 'M', s))
    if GAME == 'sw2':
        import sw2_text
        s = TAG.sub('', s); u = sw2_text.split(s)
        return sum(map(sw2_text.advance, u)) if len(u) <= 20 else 999
    if not _W:
        import sw1_font
        _W.update(sw1_font.widths()); _W['♪'] = 26
    return sum(_W[c] for c in s)


def wrap(s, px, lines):
    """Break at spaces into as few lines as fit, then balance so no line is a stub. None if it does not fit."""
    out = []
    for part in s.split('|'):
        w = part.split(' ')

        def fill(limit):
            r, cur = [], ''
            for x in w:
                t = cur + ' ' + x if cur else x
                if cur and width(t) > limit:
                    r.append(cur); cur = x
                else:
                    cur = t
            return r + [cur]
        best = fill(px)
        if any(width(x) > px for x in best):
            return None
        n, lim = len(best), px
        while n > 1 and lim > 120:
            t = fill(lim - 8)
            if len(t) > n or any(width(x) > lim - 8 for x in t):
                break
            best, lim = t, lim - 8
        out += best
    return out if len(out) <= lines else None


def lines(g, u, t):
    """the lines of one English text as they go into the game"""
    if g == 'sw4' and re.fullmatch(r'S0410:(25[3-9]\d|2[6-9]\d\d|30[01]\d)', u['id']): return [t]           # staff roll and chronology of Sakura 4: blanks at the start count
    px, ln = LIM[g][u['form']]; r = wrap(t.strip(), u.get('px', px), ln); assert r, u['id']; return r


def pages(s):
    """text of each page and the page tag that ends it"""
    p = re.split(r'(\{page\d*\})', s)
    return [(a, b) for a, b in zip(p[::2], p[1::2] + ['']) if a or b]


def units(g):
    return json.load(open('%s/text/%s/units.json' % (ROOT, g)))


def split(g):
    d = '%s/text/%s/batch' % (ROOT, g)
    os.makedirs(d, exist_ok=True); os.makedirs('%s/text/%s/en' % (ROOT, g), exist_ok=True)
    assert not glob.glob(d + '/*.tsv'), 'batches exist already'
    k, cur, size, scene = 1, [], 0, None
    brk = LIM[g]['brk']

    def flush():
        nonlocal k, cur, size, scene
        if cur:
            open('%s/b%03d.tsv' % (d, k), 'w').write('\n'.join(cur) + '\n'); k += 1
        cur, size, scene = [], 0, None
    for u in units(g):
        if 'same' in u or 'staff' in u:
            continue
        n = len(u['jp'])
        if size + n > SIZE:
            flush()
        s = u['id'].split(':')[0]
        if s != scene:
            cur.append('== ' + s); scene = s
        cur.append('\t'.join([u['id'], u['spk'], u['form'], u['jp'].replace(brk, '/').translate(GAIJI4 if g[:3] == 'sw4' else GAIJI3 if g[:3] == 'sw3' else GAIJI)])); size += n
    flush()
    print(k - 1, 'batches')


def rows(p):
    return [l.split('\t') for l in open(p, encoding='utf-8').read().split('\n') if l and not l.startswith('== ')]


CODE = re.compile(r'@(?:[A-Za-z]{1,2}-?\d+(?:,-?\d+)?|x)?|%-?\d*[a-z]', re.A)


def mod(u, i, t):
    """Overlay text ("|" = new line): same layout codes, not more lines, no line wider than the widest Japanese one (short ones get more room)"""
    import sw3_font
    err, J, W = [], u['jp'].split('|'), lambda s: sw3_font.width(CODE.sub('', s).strip(' '))
    if CODE.findall(t) != CODE.findall(u['jp']): err.append('%s: codes %s, Japanese has %s' % (i, CODE.findall(t), CODE.findall(u['jp'])))
    bad = set(re.findall(r'[^\x20-\x7e♪éèêëàâçôîïûùÉÀÇÎ]', t))
    if bad or not t.strip(): return ['%s: characters %s' % (i, bad or 'empty')]
    if len(t.split('|')) > len(J): err.append('%s: %d lines, Japanese has %d' % (i, len(t.split('|')), len(J)))
    n = max(len(CODE.sub('', x).strip('\u3000 ')) for x in J); px = max(n * 26, min(n * 26 * 1.6, 200), 90)
    return err + ['%s: line %d has %d px, room for %d' % (i, k + 1, W(x), px) for k, x in enumerate(t.split('|')) if W(x) > px]


TAGN = re.compile(r'%-?\d*[a-z]', re.A)


def online(u, i, t):
    """Online games: every letter takes one cell; "|" = new line. u['cols'] x u['rows'] = window (or the size of the Japanese text)"""
    err, pre = [], re.match(r'(?:\d[0-9A-F]{13}|\d{4}(?=[^\x00-\x7f]))?', u['jp'])[0] if u['form'] == 'hob' else ''
    if not t.startswith(pre): return ['%s: must start with the number %s' % (i, pre)]
    t = t[len(pre):]; bad = set(re.findall(r'[^\x20-\x7e♪]', t))
    if bad or not t.strip(): return ['%s: characters %s' % (i, bad or 'empty')]
    a, b = TAGN.findall(u['jp'].replace('%%%%', '|')), TAGN.findall(t)
    if a != b: err.append('%s: codes %s, Japanese has %s' % (i, b, a))
    if '....' in t or '\\n' in t or re.search(r'\b\w+-(san|kun|chan|sama|dono|han)\b', t): err.append('%s: "....", "\\n" or honorific' % i)
    c, r = u['cols'], u['rows']; L = t.split('|')
    if u['form'] == 'voice': L = [x for p in L for x in fold(p, c)]
    elif r == 1: c = max(10, c + c // 4)          # the build widens the window
    return err + ['%s: %d lines, room for %d (%s)' % (i, len(L), r, ' / '.join(L))] * (len(L) > r) + ['%s: "%s" has %d letters, room for %d' % (i, x, len(x), c) for x in L if len(x.rstrip()) > c]


def fold(p, c):
    """breaks at blanks so that no line has more than c letters"""
    out = ['']
    for w in p.split(' '):
        if out[-1] and len(out[-1]) + 1 + len(w) > c: out.append(w)
        else: out[-1] = (out[-1] + ' ' + w).strip()
    return out


def judge(g, u, i, t):
    """Problems of one English line"""
    if g == 'on': return online(u, i, t)
    if g[3:] == 'm': return mod(u, i, t)
    err = []
    if g == 'sw2':
        a, b = TAG.findall(u['jp']), TAG.findall(t)
        if [x for x in a if 'page' in x] != [x for x in b if 'page' in x] or sorted(a) != sorted(b):
            err.append('%s: tags %s, Japanese has %s' % (i, b, a))
        if re.search(r'[{}<>\\^`]', TAG.sub('', t)):
            err.append('%s: stray bracket' % i)
    if g == 'og':
        if TAGO.findall(u['jp']) != TAGO.findall(t): err.append('%s: codes %s, Japanese has %s' % (i, TAGO.findall(t), TAGO.findall(u['jp'])))
        if re.search(r'[{}<>\\^`_@]', TAGO.sub('', t)): err.append('%s: stray sign' % i)
    if g in S3:
        if sorted(TAG3.findall(u['jp'])) != sorted(TAG3.findall(t)): err.append('%s: codes %s, Japanese has %s' % (i, TAG3.findall(t), TAG3.findall(u['jp'])))
        if re.search(r'[@\\`{}<>^_]|//', TAG3.sub('', t)): err.append('%s: stray sign' % i)
    bad = set(re.findall(r'[^\x20-\x7e♪éèêëàâçôîïûùÉÀÇÎ]' if g in S3 else r'[^\x20-\x7e♪]', t))
    if bad or not t.strip():
        return ['%s: characters %s' % (i, bad or 'empty')]
    if '$' in t or '....' in t or '  ' in t:
        err.append('%s: "$", "....", or double blank' % i)
    px, ln = LIM[g][u['form']]; px = u.get('px', px)
    if u['form'] == 'choice':
        o, j = t.split('|'), u['jp'].split(LIM[g]['brk'])
        if len(o) != len(j):
            err.append('%s: %d options, Japanese has %d' % (i, len(o), len(j)))
        err += ['%s: option %d too wide (%d of %d px)' % (i, k + 1, width(x), px) for k, x in enumerate(o) if width(x) > px]
    elif any(wrap(p.strip(), px, ln) is None for p, _ in pages(t)):
        err.append('%s: does not fit %d lines (%d px of about %d): %s' % (i, ln, width(t.replace('|', ' ')), px * ln - 60, t))
    if re.search(r'\b\w+-(san|kun|chan|sama|dono|han)\b', t):
        err.append('%s: honorific' % i)
    return err


def fixes(g, p, apply=False):
    """Check a reviewer's fix file; apply writes the lines into the batches"""
    U, F, err = {u['id']: u for u in units(g)}, {}, []
    for r in rows(p):
        if len(r) != 2 or r[0] not in U or 'same' in U[r[0]]:
            err.append('%s: unknown id or not id<TAB>text' % r[0]); continue
        F[r[0]] = r[1]; err += judge(g, U[r[0]], *r)
    print('\n'.join(err[:60])); print('%s: %d fixes, %d errors' % (p, len(F), len(err)))
    if apply and not err:
        for q in glob.glob('%s/text/%s/en/*.tsv' % (ROOT, g)):
            old = open(q, encoding='utf-8').read()
            new = '\n'.join(l.split('\t')[0] + '\t' + F[l.split('\t')[0]] if '\t' in l and l.split('\t')[0] in F else l for l in old.split('\n'))
            if new != old:
                open(q, 'w', encoding='utf-8').write(new)
    return not err


def check(g, b):
    U = {u['id']: u for u in units(g)}
    src = [r[0] for r in rows('%s/text/%s/batch/%s.tsv' % (ROOT, g, b))]
    err, got = [], {}
    for r in rows('%s/text/%s/en/%s.tsv' % (ROOT, g, b)):
        if len(r) != 2:
            err.append('%s: need id<TAB>text' % r[0]); continue
        if r[0] in got:
            err.append(r[0] + ': twice')
        got[r[0]] = r[1]
    err += ['%s: missing' % i for i in src if i not in got] + ['%s: not in batch' % i for i in got if i not in src]
    for i in src:
        t = got.get(i)
        if t is None:
            continue
        err += judge(g, U[i], i, t)
    print('\n'.join(err[:60])); print('%s: %s' % (b, 'OK' if not err else '%d errors' % len(err)))
    return not err


if __name__ == '__main__':
    c, g = sys.argv[1:3]; GAME = g
    if c == 'split':
        split(g)
    elif c in ('fixes', 'apply'):
        sys.exit(0 if all([fixes(g, p, c == 'apply') for p in sys.argv[3:]]) else 1)
    elif c == 'check':
        sys.exit(0 if all([check(g, b) for b in sys.argv[3:]]) else 1)
    else:
        al = sorted(os.path.basename(p)[:-4] for p in glob.glob('%s/text/%s/batch/*.tsv' % (ROOT, g)))
        done = {os.path.basename(p)[:-4] for p in glob.glob('%s/text/%s/en/*.tsv' % (ROOT, g))}
        print('%d of %d done; left: %s' % (len(done), len(al), ' '.join(x for x in al if x not in done)))
