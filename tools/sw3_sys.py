"""Program modules inside SYSLIST.AFS: 100 options, 101 memory card screen, 102 file list; names of the files on the console's own screen.
Engine of 100 and 102 (exe 8c1dfbb0): !x=N !y=N place, !h=N !v=N size in %, !d draw, !i..!o keep the size; plain spaces are skipped; one byte per letter works (sw3_exe.ascii)"""
import re, struct
import sw3_exe, sw3_font

CELL = {100: 30, 102: 25}             # width of a full letter at !h=100 / without !h


def width(s, m, h): return sw3_font.width(s) / 26 * CELL[m] * h / 100


def enc(s):
    """"_" after a code keeps a digit of the text away from its number; such a digit is written as a full-width one"""
    if re.search('[：／]', s): return b''.join(c.encode('cp932') for c in re.sub(r'(!x(?:=|\+)\d+)_9', r'\1９', s))          # the program writes digits at fixed places
    out = b''
    for k, p in enumerate(re.split(r'(![a-z](?:[=+]\d+)?)_?', s)):
        if k % 2: out += p.encode(); continue
        n = len(re.match(r'\d?', p)[0]); out += b''.join(map(sw3_font.sjis, p[:n])) + sw3_exe.short(p[n:], sw3_font.sjis).replace(b'!', b'\x81\x49')
    return out


def centred(jp, t, m):
    """English at the middle of a Japanese string that has one text: codes stay, !x changes"""
    a = re.fullmatch(r'((?:!i)?)((?:![a-z]=\d+)*)([^!]+)((?:![a-z](?:=\d+)?)*)', jp); assert a, jp
    c = dict(re.findall(r'!([a-z])=(\d+)', a[2])); h = int(c.get('h', 100)); x = int(c['x']) + len(a[3]) * CELL[m] * h / 200
    w = width(t, m, h); k = min(1, 330 / w); codes = a[2].replace('!x=' + c['x'], '!x=%d' % round(x - w * k / 2))
    if k < 1: codes = '!h=%d' % (h * k) + codes if 'h' not in c else codes.replace('!h=%d' % h, '!h=%d' % (h * k))
    return a[1] + codes + t + a[4]


def choice(x, y, *items):
    """[frame, item, item ..]: "( Slow / Normal / Fast )", every item is drawn again alone when chosen"""
    h = 70; f = '!i!h=70!v=80!y=%d' % y; out = []; frame = f + '!x=%d(!d' % x; at = x + 12
    for k, t in enumerate(items):
        out.append('!i!h=70!v=80!x=%d!y=%d%s!d!o' % (at, y, t)); at += round(width(t, 100, h)) + 6; frame += '!x=%d%s!d' % (at, ')' if t == items[-1] else '/'); at += 14
    return [frame + '!o'] + out


TEXT = {100: {0x25cd: 'Settings', 0x25f2: 'Preferences', 0x261b: 'System', 0x2644: 'Settings', 0x2669: 'Preferences', 0x2693: 'System', 0x26bc: 'Settings',
              0x26e1: 'Cursor Speed', 0x27b6: 'Sound', 0x2866: 'Memory Card Beep', 0x290c: 'Voices', 0x29a8: 'Vibration', 0x2a4a: 'Trust Sound', 0x2aec: 'Page Sound', 0x2b15: 'Text Display',
              0x2bb7: 'Choose a System File', 0x2bea: 'Import Sakura Wars 1 & 2 Data', 0x2c21: '- Back -'},
        101: {0x7cb3: 'Select the memory card/that holds the system file/you want to use.', 0x7cfe: 'Continue the game/with this system file.', 0x7d33: 'Create a new system file/on this memory card/and start the game.',
              0x7d80: 'Copy this system file/to another memory card.', 0x7dbf: 'Delete this system file/from the memory card.', 0x7df8: 'Import the system file/of "Sakura Wars"/for Dreamcast.',
              0x7e3d: 'Import the system file/of "Sakura Wars 2"/for Dreamcast.', 0x7e84: 'Return to system file selection.', 0x7ea5: 'There is no Sakura Wars/system file/on this memory card.',
              0x7eea: 'There is no Sakura Wars 2/system file/on this memory card.', 0x7f31: 'Save to this system file/and continue the game.'},
        102: {0x61d4: '!x=400!y=138Ep. 0!d!x=325!y=170Dummy Data!d', 0x6488: 'Save', 0x64a5: 'Delete', 0x64c0: 'Cancel', 0x64dd: 'Continue', 0x6845: 'Watch Drama', 0x6899: 'Drama File', 0x714f: 'Load',
              0x68db: '!x=308!y=202Date:   !d!x+100!h=50２０００／００／００!d', 0x6e6f: 'Suspended Battle', 0x6e8e: '!x=308!y=202Play　Time!d!x=439_9!d!x+20_9!d!x+18：!d!x+17_9!d!x+20_9!d!o',
              0x6ff3: 'Memory Card Game', 0x7016: '"Two in Paris"', 0x703b: 'Erica Fontaine', 0x7066: 'Glycine Bleumer', 0x7093: 'Coquelicot', 0x70b0: 'Lobelia Carlini', 0x70d9: '!v=100!x=325!y=202Hanabi Kitaoji!d', 0x7126: 'Other Program'}}
for y, x, at, items in ((202, 297, (0x270a, 0x273b, 0x275e, 0x2787), ('Slow', 'Normal', 'Fast')), (232, 297, (0x27db, 0x280e, 0x2835), ('Stereo', 'Mono')), (262, 318, (0x2891, 0x28be, 0x28e1), ('On', 'Off')),
                        (292, 318, (0x292d, 0x295a, 0x297d), ('On', 'Off')), (322, 318, (0x29d3, 0x29fe, 0x2a21), ('On', 'Off')), (232, 318, (0x2a71, 0x2a9e, 0x2ac1), ('On', 'Off')), (292, 318, (0x2b40, 0x2b6b, 0x2b8e), ('Typed', 'Instant'))):
    TEXT[100].update(zip(at, choice(x, y, *items)))
EPISODES = ['Europe, City of Flowers', 'The Cute Magician', 'The Fair Pirate Maiden', 'The Thief Smells of Roses', 'The Bride in Black', 'Paris Holiday', 'Light from the East', 'The Angel Who Cannot Fly', 'The Fenced-In Isle', 'After God Has Gone', 'The City Lives']
PLACES = {0x6ac3: 'Champs-Élysées', 0x6af8: 'Place de la Concorde', 0x6b2b: 'Bastille Prison', 0x6b60: 'The Louvre', 0x6b93: 'The Phantom Liner', 0x6bc4: 'Opéra Garnier', 0x6bf9: 'Champs-Élysées 2', 0x6c38: 'Eiffel Tower',
          0x6c69: 'Théâtre Chat Noir', 0x6ca4: 'Notre-Dame', 0x6cd9: 'Above the Île de la Cité', 0x6d08: 'Notre-Dame 2', 0x6d47: 'Éclair Forte', 0x6d80: 'The Great Oak 1', 0x6db9: 'The Great Oak 2',
          0x6df2: 'The Great Oak 3', 0x6e2b: 'The Great Oak: Sanctum'}


def number(k): return 'Ep. %d' % k if k < 11 else 'Finale'


def texts(m, d):
    """{offset: (bytes, [offsets of the pointers])} of module m"""
    T = dict(TEXT[m]); J = lambda a: d[a:d.index(b'\0', a)].decode('cp932')
    if m == 102:
        for k, (a, b) in enumerate(zip((0x6207, 0x623a, 0x626f, 0x62a2, 0x62d9, 0x630a, 0x633b, 0x636e, 0x63a1, 0x63d6, 0x642e), EPISODES)):
            j = J(a); w = width(b, 102, 100); q = min(100, int(33000 / w)); x = 425 - w * q / 200; T[a] = '!x=%d!y=138%s!d!x=%d!y=170%s%s!d' % (490 - width(number(k + 1), 102, 100), number(k + 1), x, '!i!h=%d' % q if q < 100 else '', b) + ('!o' if q < 100 else '')
        for k, a in enumerate((0x6556, 0x6565, 0x6574, 0x6583, 0x6592, 0x65a1, 0x65b0, 0x65bf, 0x65ce, 0x65dd, 0x65ec, 0x661c)): T[a] = '!x=375%s!d' % (number(k) if k < 11 else 'Finale')
        for k, a in enumerate((0x6fca, 0x6fb5, 0x6fa0, 0x6f8b, 0x6f76, 0x6f61, 0x6f4c, 0x6f37, 0x6f22, 0x6eec, 0x6ed7)): T[a] = '!x=%d!y=138%s!d' % (490 - width(number(k + 1), 102, 100), number(k + 1))
        for a, t in PLACES.items(): w = width(t, 102, 100); q = min(1, 330 / w); assert q == 1, t; T[a] = '%s!x=%d!y=170%s!d!m=171' % (re.match(r'(!m=\d+)*', J(a))[0], 425 - w / 2, t)
    out = {0x2692: (b'\0', [o for o in range(0x23b4, 0x2550, 4) if struct.unpack_from('<I', d, o)[0] == 0x2692])} if m == 100 else {}          # end of another text, used as the empty one
    for a, t in T.items():
        j = J(a); assert re.search('[ぁ-んァ-ヶ一-龠／-ｚ]', j), (hex(a), j)
        b = b'//'.join(sw3_exe.short(x, sw3_font.sjis) for x in t.split('/')) if m == 101 else enc(t if t[0] == '!' else centred(j, t, m))
        if '：' in j and m == 102: assert b.rindex(b'!d') == j.encode('cp932').rindex(b'!d') and len(b) == len(j.encode('cp932')), t
        P = [o for o in range(0, len(d) - 3, 4) if struct.unpack_from('<I', d, o)[0] == a]; assert P, hex(a)
        out[a] = b + b'\0', P
    return out


# heads of the memory card files: 16 bytes name + 32 bytes comment; the program writes chapter (Ａ), part (b) and time (xx:xx) at fixed places
COMMENT = {'ｻｸﾗ3 ｼｽﾃﾑ ﾌｧｲﾙ  サクラ大戦３': 'SAKURA3 SYSTEM  Sakura Wars 3', 'ｻｸﾗ3 ｾｰﾌﾞ ﾌｧｲﾙ  サクラ大戦３  Ａ話b': 'SAKURA3 SAVE    Sakura 3, Ep. Ａ  b',
           'ｻｸﾗ3 ﾁｭｳﾀﾞﾝﾌｧｲﾙ サクラ大戦３  Ａ話b 戦闘中断ﾌｧｲﾙ': 'SAKURA3 BATTLE  Sakura 3, Ep. Ａ  b Battle Save '}
# Sakura 4 also writes two bytes at 12 (blank) and the part at 20
COMMENT4 = {'ｻｸﾗ4 ｼｽﾃﾑ ﾌｧｲﾙ  サクラ大戦４': 'SAKURA4 SYSTEM  Sakura Wars 4', 'ｻｸﾗ4 ｹﾞｰﾑ ﾌｧｲﾙ  サクラ大戦４  第Ａ幕  xx:xx': 'SAKURA4 SAVE    Sakura 4 Act    Ａ    xx:xx',
            'ｻｸﾗ4 ﾁｭｳﾀﾞﾝﾌｧｲﾙ サクラ大戦４  Ａ    戦闘中断ﾌｧｲﾙ': 'SAKURA4 BATTLE  Sakura 4 Act  Ａ    Battle Save '}


def patch(d, comment=COMMENT, heads=8):
    """SYSLIST.AFS in English (Sakura 4: only the heads, its menus are elsewhere)"""
    d = bytearray(d); n, = struct.unpack_from('<I', d, 4); k = 0
    for i in range(n):
        o, s = struct.unpack_from('<II', d, 8 + 8 * i)
        if i in TEXT and comment is COMMENT: b = d[o:o + s]; sw3_exe.pack(b, 0, texts(i, bytes(b))); d[o:o + s] = b
        for j, t in comment.items():
            j, t = j.encode('cp932'), t.encode('cp932')
            if d[o:o + s].startswith(j): assert len(t) <= 48; d[o:o + max(len(j), len(t))] = t.ljust(len(j)); k += 1; break
    assert k == heads, k
    return bytes(d)
