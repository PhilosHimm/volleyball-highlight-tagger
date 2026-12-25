import sys,json,itertools;exec(open('kb_test.py').read().split("if __name__")[0])
GN={'1':'Game 1','2':'Game 2','3':'Game 3','4':'Game 4','5':'Game 5 Quarter finals','6':'Game 6 Semi finals','7':'Game 7 Finals'}
J={g:json.load(open(f'out/{n}.json'))['clips'] for g,n in GN.items()};SC=np.array([[J[g][k]['scores'][0][1]-1.3,J[g][k]['scores'][0][1]-J[g][k]['scores'][1][1]-.7] for g,k in zip(G,K)])
F0,FM0=F.copy(),FM.copy();A1=HO.reshape(len(y),-1);A2=HM.reshape(len(y),-1)
def model(tr,te,wi,wr,gam,lam,sc,prior=.5):
    Q=np.hstack([F0,SC*sc]);QM=np.hstack([FM0,SC*sc]);R=np.r_[Q[tr],QM[tr]];m=R.mean(0);s=R.std(0)+.05;f=lambda q:np.clip((q-m)/s,-3,3)/np.sqrt(q.shape[1])
    I=np.r_[A1[tr],A2[tr]];mi=I.mean(0);si=np.sqrt(((I-mi)**2).sum(1).mean());fi=lambda q:(q-mi)/si
    P,Pi=f(R),fi(I);Y=np.r_[y[tr],y[tr]]
    def ker(q,qi):d=((q[:,None]-P[None])**2).sum(2);return wr*np.exp(-gam*d)+(q@P.T)+wi*(qi@Pi.T)+1
    w=np.array([1/(Y==c).sum()**prior for c in Y]);w/=w.mean();T=(Y[:,None]==CL)*2.-1
    a=np.linalg.solve(ker(P,Pi)+lam*np.diag(1/w),T);return (ker(f(Q[te]),fi(A1[te]))@a+ker(f(QM[te]),fi(A2[te]))@a)/2
def cv2_(**p):
    S=np.zeros((len(y),3))
    for g in L:te=np.where(G==g)[0];S[te]=model(np.where((G!=g)&known)[0],te,**p)
    return S
if __name__=='__main__':
    out=[]
    for wi,wr,gam,lam,sc,pr in itertools.product((1,2),(0,2),(.5,1.5),(.1,.3,1),(0,1),(.5,)):
        if wr==0 and gam!=.5:continue
        S=cv2_(wi=wi,wr=wr,gam=gam,lam=lam,sc=sc,prior=pr);out.append((np.mean(CL[S.argmax(1)][known]==y[known]),(wi,wr,gam,lam,sc,pr),S))
    out.sort(key=lambda a:-a[0])
    for a,p,S in out[:8]+out[-2:]:rep(str(p),S)
    print('median setting',np.median([a for a,_,_ in out]).round(3),'of',len(out))
    S=out[0][2];p=CL[S.argmax(1)]
    print([f'G{g} {k} truth {a} got {b} {s.round(2)}' for g,k,a,b,s in zip(G,K,y,p,S) if a!='?' and a!=b])
