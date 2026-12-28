import sys,os,difflib;sys.path.insert(0,'tools')
import ex,sw3_lip as L,sw3_db;from gdi import Gdi
game=sys.argv[1]
for k in {'sw3':['s3d1','s3d2','s3d3'],'sw4':['s4']}[game]:
    g=Gdi(ex.disc(k)); n=Gdi('build/%s/%s/disc.gdi'%(game,k)); full=set(); byv={}
    for f in g.files:
        if f[-4:] in('.SBX','.SBN'):
            r=g.read(f); S=sw3_db.load(r)[1]; full|={L.norm(s) for s in S if s}
            for v,s in L.voices(r):
                if s<len(S) and S[s]: byv.setdefault(v,[]).append((f,s,S[s]))
    seen=set()
    for f in sorted(g.files):
        if f.endswith('.LIP'):
            o,m=g.read(f),n.read(f)
            for (v,a,_),(w,b,_) in zip(L.load(o),L.load(m)):
                t=L.text(o[8:],a); x=L.norm(t)
                if v in seen or x in full or v not in byv: continue
                seen.add(v); r=max(difflib.SequenceMatcher(None,x if isinstance(x,str) else '',y if isinstance(y,str) else '').ratio() for y in [L.norm(s) for _,_,s in byv[v]])
                if r<float(sys.argv[2]): print(k,'%.2f'%r,v,t.decode('cp932','replace'),'| script:',byv[v][0][2].decode('cp932','replace'),'->',__import__('unicodedata').normalize('NFKC',L.text(m[8:],b).decode('cp932','replace')).replace('`',' '))
