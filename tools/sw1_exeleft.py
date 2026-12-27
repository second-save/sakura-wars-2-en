"""Japanese text in the exe that no .tsv covers (kanji-only lines are code)"""
import sys,re; sys.path.insert(0,'tools'); import sw1_exe
d=open('work/s1d1/1ST_READ.BIN','rb').read()
done={a for n in ('exe','mini','staff') for a,_ in sw1_exe.rows(n)}
J=re.compile(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\n]){2,}\0')
n=0
for m in J.finditer(d):
    for k in range(4):                         # the text may start up to 3 bytes into the match
        a=m.start()+k
        if a%4==0: break
    try: t=m.group()[k:-1].decode('cp932')
    except UnicodeDecodeError: continue
    kana=len(re.findall('[ぁ-ヶー]',t)); 
    if kana<2 and not re.fullmatch('[一-龥０-９Ａ-ｚ　]{2,}',t): continue
    if any(d.rfind(b'\0',0,m.start())<x<m.end() for x in done): continue
    n+=1; print(hex(a),repr(t[:70]))
print(n)
