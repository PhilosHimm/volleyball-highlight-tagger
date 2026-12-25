"""Learn the head-and-shirt recogniser from the labels and practice clips, and keep it for suggest_all.py.
Run: train.py <folder with cache_*.pkl>"""
from guess import *;from top import *
O=sys.argv[1]
src=open('exp.py').read();sys.argv=['x',O];exec(src[:src.index("print('plus")].split("for lam in")[0].replace("print(","(lambda *a:None)("),globals())
exec(src[src.index("def old(d):"):src.index("for d in D:d['old']")].replace("sf(","soft0("),globals())
import guess as G;soft0=G.soft
X=list(SX);y=list(Sy);w=[1.]*len(X)
for d in D:
    q=[z[C.index(d['truth'])]*np.exp(-((x+22)/45)**2-((yy-46)/25)**2) for z,(o,x,yy) in zip(d['Z'],d['pos'])];h=[d['F'][i] for i in np.argsort(q)[-9:]]
    X+=d['E']+h;y+=['empty']*len(d['E'])+[d['truth']]*9;w+=[1.]*len(d['E'])+[4.]*9
y=np.array(y);w=np.array(w);A0,st=pack(X);cn={c:w[y==c].sum() for c in C};v=w/np.array([cn[a] for a in y]);v/=v.sum();mu=v@A0;Bm=A0-mu;b=v@np.array([[a==c for c in C] for a in y],float);W=Bm.T@np.linalg.solve(Bm@Bm.T+.2*np.diag(1/(v*len(v))),np.array([[a==c for c in C] for a in y],float)-b)
pickle.dump(dict(st=st,mu=mu,W=W,b=b,C=C,names=names,XS=XS,YS=YS),open('D:/volleyball/samples/heads.pkl','wb'));sys.stdout.write(f'learned from {len(y)} pictures\n')
