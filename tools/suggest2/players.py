import json,cv2,numpy as np
from pathlib import Path
from look import *
B=Path('D:/volleyball');S=json.load(open(B/'samples/samples.json'));L=json.load(open(B/'samples/labels.json'));N={p['id']:p['name'] for p in json.load(open(B/'players.json',encoding='utf-8'))}
S=[s for s in S if L.get(s['id']) not in (None,'unsure')]
F=[]
caps={}
for s in S:
    im=cv2.imread(str(B/'samples/img'/(s['id']+'.jpg')));x0,y0,x1,y1=s['box'];px,py=round((x1-x0)*.15),round((y1-y0)*.06)
    ox,oy=min(px,x0),min(py,y0);sc=cv2.imread(str(B/'samples/img'/(s['id']+'.scene.jpg')))
    p=person(im,(ox,oy,ox+x1-x0,oy+y1-y0));F.append((features(p),features(p,light(sc))))
y=np.array([N.get(L[s['id']],'other') for s in S]);g=np.array([s['video'] for s in S]);C=sorted(set(y))
def fit(X,y,C,lam):
    mu=X.mean(0);K=(X-mu)@(X-mu).T;Y=np.array([[1. if a==c else 0 for c in C] for a in y]);w=np.sqrt(1/np.array([(y==a).sum() for a in y]));
    m=(w[:,None]**2*Y).sum(0)/(w**2).sum();A=(X-mu).T@np.linalg.solve(K+lam*np.diag(1/w**2)/len(y)*len(C),Y-m);return mu,A,m
def get(ks,l):
    P=[]
    for k in ks:
        X=np.array([f[l][k] for f in F]);X=X-X.mean(0);P.append(X/np.sqrt((X**2).sum(1).mean()))
    return np.hstack(P)
def loo(X,lam):
    Z=np.zeros((len(y),len(C)))
    for v in set(g):
        t=g!=v;mu,A,m=fit(X[t],y[t],C,lam);Z[~t]=(X[~t]-mu)@A+m
    return Z
if __name__=='__main__':
    print(len(y),C)
    for ks in (['hist'],['mean'],['hog'],['hist','mean'],['hist','mean','hog']):
        for l in (0,1):
            X=get(ks,l);print(ks,'light-corrected' if l else 'raw',[round((np.array(C)[loo(X,a).argmax(1)]==y).mean(),2) for a in (.003,.01,.03,.1,.3)])
    X=get(['hist','mean','hog'],0);Z=loo(X,.03);p=np.array(C)[Z.argmax(1)]
    print('confusion rows=truth',C);[print(f'{a:8}',[int(((y==a)&(p==b)).sum()) for b in C]) for a in C]
    print({v:round((p[g==v]==y[g==v]).mean(),2) for v in sorted(set(g))})
