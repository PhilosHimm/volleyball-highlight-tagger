import sys,pickle,numpy as np,cv2,kb;from kb_labels import L
O=sys.argv[1];G=[];K=[];y=[];C=[];F=[]
for g,v in L.items():
    R=pickle.load(open(f'{O}/feat{g}.pkl','rb'))
    for (k,(c,f)),a in zip(R.items(),v):G.append(g);K.append(k);y.append(a);C.append(c);F.append(f)
G=np.array(G);y=np.array(y);F=np.array(F);old=np.where(F[:,-1]>0,'B','K');F=F[:,:-1];CL=np.array(['K','B','X']);known=y!='?'
HO=np.array([[kb.hog(im) for im in c] for c in C]);HM=np.array([[kb.hog(im[:,::-1]) for im in c] for c in C])
FL=np.ones(F.shape[1])
FM=F.copy();mir=[i*5+j for i in range(5) for j in (0,2)]+[25+9*i+4 for i in range(3)]+[25+27+2];FM[:,mir]*=-1
def fit(tr,offs,wi,wf,lam):
    A=np.r_[HO[tr][:,offs].reshape(len(tr),-1),HM[tr][:,offs].reshape(len(tr),-1)];Q=np.r_[F[tr],FM[tr]];Y=np.r_[y[tr],y[tr]]
    mA=A.mean(0);sA=np.sqrt(((A-mA)**2).sum(1).mean());mQ=Q.mean(0);sQ=Q.std(0)+.05
    X=np.hstack([wi*(A-mA)/sA,wf*(Q-mQ)/sQ/np.sqrt(Q.shape[1])]);cn=np.array([(Y==c).sum() for c in Y]);w=1/cn;w/=w.sum();T=(Y[:,None]==CL).astype(float);mu=w@X;b=w@T;Xc=X-mu
    W=Xc.T@np.linalg.solve(Xc@Xc.T+lam*np.diag(1/(w*len(w))),T-b)
    def pr(i,m=False):
        a=np.hstack([wi*((HM if m else HO)[i][:,offs].reshape(len(i),-1)-mA)/sA,wf*((FM if m else F)[i]-mQ)/sQ/np.sqrt(F.shape[1])]);return (a-mu)@W+b
    return lambda i:(pr(i)+pr(i,True))/2
def cv(**p):
    S=np.zeros((len(y),3))
    for g in L:
        te=np.where(G==g)[0];S[te]=fit(np.where((G!=g)&known)[0],**p)(te)
    return S
def rep(n,S):
    p=CL[S.argmax(1)];k=known;kb_=k&(y!='X');pk=np.where(S[:,0]>S[:,1],'K','B')
    print(f"{n:34} all three {np.mean(p[k]==y[k]):.3f} | kill/block only {np.mean(pk[kb_]==y[kb_]):.3f} wrong {np.sum(pk[kb_]!=y[kb_])} | X caught {np.sum((p=='X')&(y=='X'))}/{np.sum(y=='X')} real lost {np.sum((p=='X')&kb_)}")
if __name__=='__main__':
    print('n',known.sum(),'old rule: all',np.mean(old[known]==y[known]).round(3),'kill/block',np.mean(old[known&(y!='X')]==y[known&(y!='X')]).round(3))
    for lam in (.03,.1,.3):
        rep(f'ball only {lam}',cv(offs=[3],wi=0,wf=1,lam=lam))
        for offs in ([3],[1,2,3],[0,1,2,3,4,5]):rep(f'pics {offs} {lam}',cv(offs=offs,wi=1,wf=0,lam=lam));rep(f'both {offs} {lam}',cv(offs=offs,wi=1,wf=1,lam=lam))
