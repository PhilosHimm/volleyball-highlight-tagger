"""Head-and-shirt recogniser, for hitters in the air above their teammates."""
import cv2,numpy as np
import players as P
from look import light,outline
BW,BH=.42,.55                                             # patch size in body heights
_w=np.exp(-((np.linspace(-1,1,48))/.6)**2)[None,:].repeat(64,0).astype(np.float32)
def grab(im,cx,top,H):                                    # patch whose top edge is the top of the head
    M=np.float32([[48/(BW*H),0,24-cx*48/(BW*H)],[0,64/(BH*H),-top*64/(BH*H)]]);return cv2.warpAffine(im,M,(48,64),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
def feat(p,lt):
    lab=cv2.cvtColor((np.clip(p.astype(np.float32)*(200/lt),0,255)/255).astype(np.float32),cv2.COLOR_BGR2LAB);H=[]
    for a,z in ((0,14),(12,24),(22,36),(34,48),(46,64)):
        for xs in ((0,48),(0,14),(34,48)):
            x=lab[a:z,xs[0]:xs[1]].reshape(-1,3);wt=_w[a:z,xs[0]:xs[1]].ravel() if xs==(0,48) else np.ones(len(x),np.float32)
            for ch,(lo,hi,n) in enumerate(((0,100,10),(-30,30,10),(-50,30,12))):
                t=np.clip((x[:,ch]-lo)/(hi-lo)*(n-1),0,n-1.001);i=t.astype(int);f=t-i;H.append(np.sqrt((np.bincount(i,wt*(1-f),n)+np.bincount(i+1,wt*f,n)[:n])/wt.sum())*(1 if xs==(0,48) else .5))
    return np.concatenate(H),outline(cv2.resize(p,(48,96)))*.5
CL=P.C+['empty']
def stills(rng,k=4):
    """Patches from the labelled screenshots, with small shifts, and pieces of floor, wall and net as 'empty'."""
    X=[];y=[];vid=[];t=[]
    for s,c in zip(P.S,P.y):
        im=cv2.imread(f"D:/volleyball/samples/img/{s['id']}.jpg");x0,y0,x1,y1=s['box'];h=y1-y0;px,py=min(round((x1-x0)*.15),x0),min(round(h*.06),y0);sc=cv2.imread(f"D:/volleyball/samples/img/{s['id']}.scene.jpg");lt=light(sc)
        for j in range(k):
            H=h*(1 if j==0 else rng.uniform(.9,1.12));cx=px+(x1-x0)/2+(0 if j==0 else rng.uniform(-.05,.05)*h);tp=py+(0 if j==0 else rng.uniform(-.05,.05)*h);X.append(feat(grab(im,cx,tp,H),lt));y.append(c);vid.append(s['video']);t.append(s['t'])
    return X,y,vid,t
def pack(X,st=None):
    A=np.array([x[0] for x in X]);G=np.array([x[1] for x in X])
    if st is None:st=[(a.mean(0),np.sqrt(((a-a.mean(0))**2).sum(1).mean())) for a in (A,G)]
    return np.hstack([(A-st[0][0])/st[0][1],.7*(G-st[1][0])/st[1][1]]),st
