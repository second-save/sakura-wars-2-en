"""which files of a build are bigger than on the original disc, against the biggest original file of the same kind"""
import sys,os,collections;sys.path.insert(0,'tools')
import ex;from gdi import Gdi
for k,b in [a.split('=') for a in sys.argv[1:]]:
    o=Gdi(ex.disc(k)); n=Gdi(b+'/disc.gdi'); kind=lambda f:(os.path.dirname(f),os.path.splitext(f)[1]); M=collections.Counter()
    for f,v in o.files.items(): M[kind(f)]=max(M[kind(f)],v[1])
    G=[(n.files[f][1],v[1],f) for f,v in o.files.items() if f in n.files and n.files[f][1]>v[1] and not f.endswith('.SFD')]
    print(k,'grown',len(G),'| over the biggest of their kind:',[(a,M[kind(f)],f) for a,_,f in sorted(G,reverse=True) if a>M[kind(f)]][:12])
    print('   most grown',sorted(((a-c,a,c,f) for a,c,f in G),reverse=True)[:5])
