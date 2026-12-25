"""What a person looks like, as numbers: colours by body height, plus outline. Boxes are x0,y0,x1,y1 pixels."""
import cv2, numpy as np
BANDS=((0,.10),(.08,.18),(.18,.32),(.30,.46),(.46,.60),(.58,.74),(.74,.90),(.88,1.0))
W=np.exp(-((np.linspace(-1,1,48))/.55)**2)[None,:].repeat(128,0).astype(np.float32)   # middle of the box counts most
def outline(p):
    """Edge directions in 8 px cells: body shape, hat, sleeves, knee pads, shirt print."""
    a=cv2.cvtColor(cv2.resize(p,(48,96)),cv2.COLOR_BGR2GRAY).astype(np.float32);gx=cv2.Sobel(a,cv2.CV_32F,1,0,ksize=1);gy=cv2.Sobel(a,cv2.CV_32F,0,1,ksize=1)
    m=np.hypot(gx,gy);b=((np.arctan2(gy,gx)%np.pi)/np.pi*9).astype(int)%9;H=np.zeros((12,6,9),np.float32)
    np.add.at(H,(np.arange(96)[:,None]//8,np.arange(48)[None,:]//8,b),m)
    return np.concatenate([(lambda v:np.minimum(v/(np.linalg.norm(v)+20),.3))(H[i:i+2,j:j+2].ravel()) for i in range(11) for j in range(5)])
def person(frame,box):
    h,w=frame.shape[:2];x0,y0,x1,y1=box
    c=frame[max(0,int(y0)):min(h,int(y1)),max(0,int(x0)):min(w,int(x1))]
    return cv2.resize(c,(48,128),interpolation=cv2.INTER_AREA) if c.size else None
def light(frame):
    """Brightness and tint of the scene, to compare shots taken under different lights."""
    s=cv2.resize(frame,(160,90),interpolation=cv2.INTER_AREA).reshape(-1,3).astype(np.float32);return np.maximum(np.percentile(s,75,axis=0),30)
def features(p,lt=None):
    q=p.astype(np.float32)
    if lt is not None:q=np.clip(q*(200/lt),0,255)
    lab=cv2.cvtColor((q/255).astype(np.float32),cv2.COLOR_BGR2LAB);H=[];M=[]
    for a,z in BANDS:
        s=slice(int(a*128),max(int(a*128)+1,int(z*128)));x=lab[s].reshape(-1,3);wt=W[s].ravel()
        soft=[]
        for ch,(lo,hi,n) in enumerate(((0,100,12),(-30,30,12),(-50,30,14))):
            t=np.clip((x[:,ch]-lo)/(hi-lo)*(n-1),0,n-1.001);i=t.astype(int);f=t-i;v=np.zeros(n);np.add.at(v,i,wt*(1-f));np.add.at(v,i+1,wt*f);soft.append(np.sqrt(v/wt.sum()))
        H.append(np.concatenate(soft))
        for part in (slice(0,12),slice(12,24),slice(24,36),slice(36,48)):M.append(np.r_[lab[s][:,part].reshape(-1,3).mean(0)/np.array([25,8,10]),lab[s][:,part,0].std()/15])
    g=outline(p)
    return dict(hist=np.concatenate(H),mean=np.concatenate(M),hog=g)
