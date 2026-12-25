import sys;from pathlib import Path;sys.path[:0]=[str(Path(__file__).resolve().parents[2]/'tagger')]
from prepare import frame_times
from ball import *;from flights import *
def chain(name,r,A,TM):
    i0,i1=np.searchsorted(TM,[r['start']-1.5,r['end']+.5]);a=A[i0:i1];a=a[a[:,1]>0];F=a[:,0].astype(int);X,Y=a[:,2],a[:,3];L=[]
    for s in flights(F,X,Y):
        s=np.array(s);t=TM[F[s]];u=t-t.mean();q=np.polyfit(u,Y[s],2);res=np.abs(Y[s]-np.polyval(q,u)).mean()
        e=ends(F,X,Y,list(s));L.append(dict(t0=t[0]-r['start'],t1=t[-1]-r['start'],n=len(s),Z=1500*9.8/(2*q[0]) if q[0]>20 else np.nan,res=res,x0=e[0][1]/19.2,y0=e[0][2]/10.8,x1=e[1][1]/19.2,y1=e[1][2]/10.8,f0=int(F[s[0]]),f1=int(F[s[-1]])))
    return L
if __name__=='__main__':
    A=track('Game 1');TM=np.array(frame_times(B/'sessions/Game 1/proxy.mp4'));N=names()
    for r in state('Game 1')['rallies']:
        if not r['tags']:continue
        print(r['id'],N[r['tags'][0]['player']],r['tags'][0]['action'])
        for f in chain('Game 1',r,A,TM)[-11:]:print(f"   {f['t0']:5.1f}-{f['t1']:5.1f}  ({f['x0']:3.0f},{f['y0']:3.0f})->({f['x1']:3.0f},{f['y1']:3.0f})  n{f['n']:3}  depth {f['Z']:5.1f}  err {f['res']:.1f}")
