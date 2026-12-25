import pickle,glob,sys,time;from top import *
D=[x for f in sorted(glob.glob(sys.argv[1]+'/cache_*.pkl')) for x in pickle.load(open(f,'rb'))];C=CL;names=[c for c in P.C if c!='other'];ix=[C.index(n) for n in names]
rng=np.random.default_rng(1);SX,Sy,Sv,St=stills(rng);t0=time.time()
XS=(-80,-64,-48,-32,-16,0,16,32,48);YS=(22,34,46,58,70)       # head top relative to the ball, in 1/200 body heights
for d in D:
    d['F']=[];d['pos']=[]
    for o,(im,lt) in d['C'].items():
        if o not in (-3,0,3):continue
        for x in XS:
            for y in YS:d['F'].append(feat(grab(im,200+x,60+y,200),lt));d['pos'].append((o,x,y))
    d['E']=[feat(grab(d['C'][0][0],200+x,60+y,200),d['C'][0][1]) for x,y in ((-150,60),(150,60),(-120,-40),(120,-40),(0,-60),(-150,120),(150,120))]
print('patches',round(time.time()-t0),'s')
def soft(z,k=5):e=np.exp((z-z.max())*k);return e/e.sum()
def run(contact,lam=.03,sx=34,mu0=-22,wbg=1):
    R=[]
    for g in sorted({d['g'] for d in D}):
        te=[d for d in D if d['g']==g];tr=[d for d in D if d['g']!=g]
        k=[i for i in range(len(Sy)) if not any(Sv[i]==d['g'] and d['t'][0]-3<St[i]<d['t'][1]+3 for d in te)]
        X=[SX[i] for i in k];y=[Sy[i] for i in k]
        for d in tr:
            X+=d['E'];y+=['empty']*len(d['E'])
        if contact:
            # where the first model sees the known hitter best in the other games becomes an example too
            for d in tr:
                if d.get('hit') is not None:X+=d['hit'];y+=[d['truth']]*len(d['hit'])
        A,st=pack(X);m,W,b=P.fit(A,np.array(y),C,lam)
        for d in te:
            Z=(pack(d['F'],st)[0]-m)@W+b;S=np.zeros(len(names));d['Z']=Z
            for z,(o,x,yy) in zip(Z,d['pos']):
                pr=np.exp(-((x-mu0)/sx)**2-((yy-46)/22)**2);s=soft(z);S+=pr*s[ix]*max(0,z[ix].max())**2
            d['S']=S/S.sum();R.append((d['truth'],names[int(S.argmax())],d))
    return R
def score(R,key='S'):
    a=sum(d['truth']==names[int(d[key].argmax())] for *_,d in R);b=sum(d['truth'] in [names[i] for i in np.argsort(-d[key])[:2]] for *_,d in R);return a,b
R=run(False);print('heads and shirts only:',score(R),'of',len(R))
for d in D:                                                      # best-placed view of the known hitter
    q=[z[C.index(d['truth'])]*np.exp(-((x+22)/45)**2-((y-46)/25)**2) for z,(o,x,y) in zip(d['Z'],d['pos'])];d['hit']=[d['F'][i] for i in np.argsort(q)[-3:]]
from guess import soft as sf
def old(d):
    S=np.zeros(len(P.C));bx,by=d['d']['x']*12.8,d['d']['y']*7.2;H=1750/d['Zc']
    for o,w in ((-40,.5),(-26,.7),(-13,.9),(0,1.2),(13,1),(26,1),(40,1),(55,.7)):
        for p in d['P'][o]:
            x0,y0,x1,y1=p['b'];h=y1-y0
            if h<135 or y1<390:continue
            dx=max(0,abs((x0+x1)/2-bx)-(x1-x0)*.3)/h;far=np.log(1750/h/d['Zc'])/.27;up=(y0-by)/H
            dy=(max(0,up-.32)/.12 if abs(o)<9 else max(0,up-.55)/.3 if abs(o)<20 else 0)+max(0,-up-.45)/.3;S+=w*(2.5 if abs(o)<9 and up<.32 else 1)*np.exp(-(dx/.28)**2-dy**2-far**2)*sf(p['z'])
    S=S[[P.C.index(n) for n in names]];return S/max(.3,S.sum())
for d in D:d['old']=old(d)
print('boxes only:',score(R,'old'))

def run2(rep,nh,agg,lam=.03,sx=34,k=5,hogw=1):
    R=[]
    for g in sorted({d['g'] for d in D}):
        te=[d for d in D if d['g']==g];tr=[d for d in D if d['g']!=g];ke=[i for i in range(len(Sy)) if not any(Sv[i]==d['g'] and d['t'][0]-3<St[i]<d['t'][1]+3 for d in te)]
        X=[SX[i] for i in ke];y=[Sy[i] for i in ke];w=[1.]*len(X)
        for d in tr:
            X+=d['E'];y+=['empty']*len(d['E']);w+=[1.]*len(d['E']);h=d['hits'][-nh:];X+=h;y+=[d['truth']]*len(h);w+=[rep]*len(h)
        y=np.array(y);w=np.array(w);A,st=pack(X);n={c:w[y==c].sum() for c in C};v=w/np.array([n[a] for a in y]);v/=v.sum();mu=v@A;B=A-mu;Y=np.array([[a==c for c in C] for a in y],float);b=v@Y
        W=B.T@np.linalg.solve(B@B.T+lam*np.diag(1/(v*len(v))),Y-b)
        for d in te:
            Z=(pack(d['F'],st)[0]-mu)@W+b;V=[]
            for z,(o,x,yy) in zip(Z,d['pos']):V.append(np.exp(-((x+22)/sx)**2-((yy-46)/22)**2)*soft(z,k)[ix]*max(0,z[ix].max())**2)
            V=np.array(V);S=V.sum(0) if agg=='sum' else np.sort(V,0)[-6:].sum(0);d['S']=S/S.sum();R.append((d['truth'],names[int(S.argmax())],d))
    return R
for d in D:
    q=[z[C.index(d['truth'])]*np.exp(-((x+22)/45)**2-((y-46)/25)**2) for z,(o,x,y) in zip(d['Z'],d['pos'])];d['hits']=[d['F'][i] for i in np.argsort(q)[-9:]]
def rep(R):
    o=[]
    for a in (0,.5,1):
        for d in D:d['mix']=d['S']+a*d['old']
        o.append(score(R,'mix'))
    return o
print('boxes only',score(R,'old'))
R=run2(4,9,'sum',.2)
for d in D:d['mix']=d['S']+d['old']
for g in sorted({d['g'] for d in D}):
    Q=[(t,p,d) for t,p,d in R if d['g']==g];print(g,score(Q,'mix'),'of',len(Q),[(d['id'],str(t),str(names[int(d['mix'].argmax())])) for t,_,d in Q if names[int(d['mix'].argmax())]!=t])
