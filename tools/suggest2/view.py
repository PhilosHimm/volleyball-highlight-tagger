import sys,pickle,cv2,numpy as np
import players as P
from look import *
from ball import names
O=sys.argv[1];D=pickle.load(open(O+'/scan.pkl','rb'));N=names()
tr=np.array([v!='Game 1' for v in P.g]) if '--hide' in sys.argv else np.ones(len(P.y),bool)   # --hide: learn only from the other games
KS=['hist','mean','hog'];ST=[]
def prep():
    X=[]
    for k in KS:
        A=np.array([f[1][k] for f in P.F]);m=A.mean(0);s=np.sqrt(((A-m)**2).sum(1).mean());ST.append((m,s));X.append((A-m)/s)
    return np.hstack(X)
X=prep();mu,A,m0=P.fit(X[tr],P.y[tr],P.C,.03)
def name(px,lt):
    f=features(px,lt);x=np.concatenate([(f[k]-m)/s for k,(m,s) in zip(KS,ST)]);return (x-mu)@A+m0
def group(ps,lt):
    """One entry per person in a nine-frame look, with averaged name scores."""
    G={}
    for p in ps:G.setdefault(p['q'],[]).append(p)
    R=[]
    for q,v in G.items():
        z=[name(p['px'],lt) for p in v if p.get('px') is not None]
        if z:R.append(dict(b=np.mean([p['b'] for p in v],0),z=np.mean(z,0),touch=max(p['touch'] for p in v),act=max(p['act'] for p in v),h=np.mean([p['b'][3]-p['b'][1] for p in v])))
    return R
if __name__=='__main__':
    rows=[];C=P.C
    for d in D:
        T=[t for t in d['T'] if t['img'] is not None][-8:];row=[]
        for t in T:
            im=t['img'].copy();bx,by=t['x']/1.5,t['y']/1.5
            for p in group(t['who'].get(0,[]),t.get('light')):
                b=p['b'].astype(int);cv2.rectangle(im,b[:2].tolist(),b[2:].tolist(),(80,255,80),1);k=p['z'].argmax();cv2.putText(im,f"{C[k][:4]} {p['z'][k]:.1f}",(int(b[0]),int(b[1])+12),0,.42,(0,255,255),1)
            cv2.circle(im,(int(bx),int(by)),11,(0,0,255),2);x0=int(np.clip(bx-165,0,1280-330));y0=int(np.clip(by-110,0,720-290));c=im[y0:y0+290,x0:x0+330].copy()
            cv2.putText(c,f"{t['kind']} +{t['t']-d['r']['start']:.1f}s",(4,284),0,.45,(255,255,255),1);row.append(c)
        while len(row)<8:row.insert(0,np.zeros((290,330,3),np.uint8))
        g=d['r']['tags'][0];cv2.putText(row[0],f"{d['r']['id']} {N[g['player']]} {g['action']}",(4,16),0,.55,(255,255,255),2);rows.append(np.hstack(row))
    cv2.imwrite(O+'/who1.jpg',np.vstack(rows[:7]));cv2.imwrite(O+'/who2.jpg',np.vstack(rows[7:]))
