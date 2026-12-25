"""Kill, block or neither: judged from how the ball comes and goes and from the shape of the arms around it."""
import cv2,numpy as np
OFF=(-10,-6,-3,0,3,6);BALL_W=1.6;SW,SH=64,80
def height(d,z0):return 1750/float(np.clip(z0 or np.clip(d['Z'],3,13)*1.1,3.5,14))
def hog(im,cell=8):
    a=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32);h,w=a.shape;gx=cv2.Sobel(a,cv2.CV_32F,1,0,ksize=1);gy=cv2.Sobel(a,cv2.CV_32F,0,1,ksize=1);m=np.hypot(gx,gy);b=((np.arctan2(gy,gx)%np.pi)/np.pi*9).astype(int)%9
    H=np.zeros((h//cell,w//cell,9),np.float32);np.add.at(H,(np.arange(h)[:,None]//cell,np.arange(w)[None,:]//cell,b),m)
    return np.concatenate([(lambda v:np.minimum(v/(np.linalg.norm(v)+20),.3))(H[i:i+2,j:j+2].ravel()) for i in range(h//cell-1) for j in range(w//cell-1)])
def crops(cap,TM,d,z0):
    """Small pictures around the touch, sized by how far away the ball is: ball a quarter of the way down."""
    H=height(d,z0);x,y=d['x']*12.8,d['y']*7.2;R=[]
    for o in OFF:
        f=int(np.clip(d['f']+o,1,len(TM)-2));cap.set(0,(TM[f]-.002)*1000);ok,im=cap.read();s=SW/(1.0*H)
        if not ok:im=np.zeros((720,1280,3),np.uint8)
        R.append(cv2.warpAffine(im,np.float32([[s,0,SW/2-x*s],[0,s,SH*.25-y*s]]),(SW,SH),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE))
    return R
def flight(d,L,A,lo,TM,z0,z1):
    """Ball numbers: A = tracker rows around the touch starting at frame lo."""
    f=d['f'];H=height(d,z0);a=A[A[:,1]>0];F=a[:,0]-f;X=a[:,2]/1.5/H;Y=a[:,3]/1.5/H;k=d['i'];cur=L[k];bx,by=d['x']*12.8/H,d['y']*7.2/H
    def vel(p,q,deg=1):
        s=(F>=p)&(F<=q)
        if s.sum()<3:return [0,0,0,0,0]
        u=F[s];return [*(np.polyfit(u,X[s],1)[:1]*30),*(np.polyfit(u,Y[s],1)[:1]*30),float(np.median(X[s])-bx),float(np.median(Y[s])-by),1]
    R=vel(-12,-3)+vel(-28,-13)+vel(2,8)+vel(8,18)+vel(18,34)
    def fl(g):return [0]*9 if g is None else [np.nan_to_num(np.clip(g['Z'],0,25),nan=0)/10,float(np.isfinite(g['Z'])),g['n']/40,g['res']/10,(g['x1']-g['x0'])/30,g['y0']/40,g['y1']/40,(g['t1']-g['t0']),1]
    R+=fl(cur)+fl(L[k-1] if k else None)+fl(L[k+1] if k+1<len(L) else None)
    R+=[(cur['t0']-L[k-1]['t1']) if k else 3,(L[k+1]['t0']-cur['t1']) if k+1<len(L) else 3,d['x']/50-1,d['y']/40,abs(d['x']/50-1),float(np.log(z0/8)) if z0 else 0,float(bool(z0)),float(np.log(z1/z0)) if z0 and z1 else 0,float(bool(z0 and z1)),H/200,min(6,sum(g['n']>=25 for g in L[k+1:]))/3,min(6,sum(g['n']>=25 for g in L[:k]))/3,float(d['act']=='block')]
    R=np.array(R,float);R[:25]=np.clip(R[:25],-3,3);return np.clip(R,-4,4)
CL=('K','B','X');ACT=dict(K='kill',B='block')
MIR=[i*5+j for i in range(5) for j in (0,2)]+[25+9*i+4 for i in range(3)]+[25+27+2]
def rows(C,F):
    """Each moment and its mirror image: arm outlines and ball numbers (last ball number, the old rule's guess, is left out)."""
    F=np.array(F)[:,:-1];M=F.copy();M[:,MIR]*=-1
    return np.array([np.concatenate([hog(i) for i in c]) for c in C]),np.array([np.concatenate([hog(i[:,::-1]) for i in c]) for c in C]),F,M
def _ker(q,qi,m):
    f=np.clip((q-m['m'])/m['s'],-3,3)/np.sqrt(q.shape[1]);i=(qi-m['mi'])/m['si'];return 2*np.exp(-1.5*((f[:,None]-m['P'][None])**2).sum(2))+f@m['P'].T+i@m['Pi'].T+1
def learn(A1,A2,F,M,y,lam=.3):
    R=np.r_[F,M];I=np.r_[A1,A2];Y=np.r_[y,y];m=dict(m=R.mean(0),s=R.std(0)+.05,mi=I.mean(0));m['si']=np.sqrt(((I-m['mi'])**2).sum(1).mean())
    m['P']=np.clip((R-m['m'])/m['s'],-3,3)/np.sqrt(R.shape[1]);m['Pi']=(I-m['mi'])/m['si'];w=np.array([(Y==c).sum()**-.5 for c in Y]);w/=w.mean()
    m['a']=np.linalg.solve(_ker(R,I,m)+lam*np.diag(1/w),(Y[:,None]==np.array(CL))*2.-1);return m
def judge(m,A1,A2,F,M):return (_ker(F,A1,m)@m['a']+_ker(M,A2,m)@m['a'])/2
