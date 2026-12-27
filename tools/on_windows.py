"""Lists online window lines (D_WINDOW) wider than the widest Japanese line of the same window type."""
import json,glob,collections,re
E={}
for p in glob.glob('text/on/en/*.tsv'):
    for l in open(p):
        t=l.rstrip('\n').split('\t')
        if len(t)>1: E[t[0]]=(t[1],p)
W=lambda s:sum(1 if ord(c)<128 else 2 for c in re.sub('\ue4a7.{4}|[\ue000-\uf8ff]','',s))
C=collections.defaultdict(lambda:[0,0]); U=[]
for u in json.load(open('text/on/units.json')):
    if u['id'].startswith('D_WINDOW') and re.match(r'\d{14}',u['jp']):
        L=[x.strip() for x in u['jp'][14:].split('%%%%')]; k=u['jp'][4:8]; C[k][0]=max(C[k][0],max(map(W,L))); C[k][1]=max(C[k][1],len(L)); U.append((u,k))
n=0
for u,k in U:
    e=E[u['id']][0][14:].split('|'); w=max(map(W,e))
    if w>C[k][0]: n+=1; print(u['id'],k,'win',C[k],'own',max(W(x) for x in u['jp'][14:].split('%%%%')),'|'.join(e))
print(n,len(U))
