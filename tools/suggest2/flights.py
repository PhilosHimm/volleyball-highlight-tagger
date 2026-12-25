"""Split the ball's path into flights. Where one flight meets the next, somebody (or the floor) touched the ball."""
import numpy as np
def flights(F,X,Y,tol=16,gap=14):
    """F frame numbers with the ball seen, X/Y in 1920x1080. Returns lists of indices, one per flight."""
    out=[];n=len(F);i=0;used=np.zeros(n,bool)
    def pred(s,f):
        k=s[-12:];t=F[k]-F[k[-1]];d=min(2 if len(k)>=7 else 1,len(k)-1)
        return np.polyval(np.polyfit(t,X[k],min(d,1) if len(k)<9 else d),f-F[k[-1]]),np.polyval(np.polyfit(t,Y[k],d),f-F[k[-1]])
    while i<n:
        if used[i]:i+=1;continue
        s=[i];j=i+1;miss=0
        while j<n and F[j]-F[s[-1]]<=gap:
            if used[j]:j+=1;continue
            dt=F[j]-F[s[-1]]
            if len(s)<3:
                ok=np.hypot(X[j]-X[s[-1]],Y[j]-Y[s[-1]])<=45*dt and dt<=3
                if len(s)==2 and ok:px,py=pred(s,F[j]);ok=np.hypot(px-X[j],py-Y[j])<=tol*1.3
            else:
                px,py=pred(s,F[j]);ok=np.hypot(px-X[j],py-Y[j])<=tol*(1+.12*(dt-1))
            if ok:s.append(j);miss=0
            else:
                miss+=1
                if miss>=4:break
            j+=1
        if len(s)>=6 and np.hypot(np.ptp(X[s]),np.ptp(Y[s]))>35:out.append(s);used[s]=True;i=s[-1]
        else:i+=1
    return sorted(out,key=lambda s:F[s[0]])
def ends(F,X,Y,s,k=8):
    """Position and speed (px per frame) at both ends of a flight."""
    r=[]
    for q,f in ((s[:k],F[s[0]]),(s[-k:],F[s[-1]])):
        t=F[q]-f;px=np.polyfit(t,X[q],1);py=np.polyfit(t,Y[q],min(2,len(q)-1));r.append((f,np.polyval(px,0),np.polyval(py,0),px[0],np.polyval(np.polyder(py),0)))
    return r
def touches(F,X,Y,maxgap=26):
    fl=flights(F,X,Y);E=[ends(F,X,Y,s) for s in fl];T=[]
    for a in range(len(fl)):
        # link to the next flight that starts soon after
        if a==0 or E[a][0][0]-E[a-1][1][0]>maxgap:T.append(dict(kind='start',f=int(E[a][0][0]),x=E[a][0][1],y=E[a][0][2],v0=None,v1=E[a][0][3:],n=len(fl[a])))
        if a+1<len(fl) and E[a+1][0][0]-E[a][1][0]<=maxgap:
            p,q=E[a][1],E[a+1][0];ts=np.arange(p[0]-3,q[0]+4);d=np.hypot(p[1]+p[3]*(ts-p[0])-q[1]-q[3]*(ts-q[0]),p[2]+p[4]*(ts-p[0])-q[2]-q[4]*(ts-q[0]));k=int(d.argmin());f=ts[k]
            T.append(dict(kind='touch',f=int(f),x=(p[1]+p[3]*(f-p[0])+q[1]+q[3]*(f-q[0]))/2,y=(p[2]+p[4]*(f-p[0])+q[2]+q[4]*(f-q[0]))/2,v0=p[3:],v1=q[3:],n=len(fl[a+1]),miss=float(d[k])))
        else:T.append(dict(kind='end',f=int(E[a][1][0]),x=E[a][1][1],y=E[a][1][2],v0=E[a][1][3:],v1=None,n=len(fl[a])))
    return T
