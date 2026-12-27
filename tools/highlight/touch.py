"""Every ball flight around the end of a clip: play is long linked flights, after the point only scraps are left.
Run: touch.py <outdir> "<game>"   writes f<N>.json: {clip: [flight, ...]}, times in the whole video."""
import sys,json,time,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tagger'),str(ROOT/'tools/suggest2')]
from ball import *;from depth import chain;from prepare import frame_times
BACK,AHEAD=11,8            # seconds looked at before and after the automatic end
def window(r,nxt):return dict(r,start=max(0,r['start'] if r['end']-r['start']<BACK else r['end']-BACK),end=min(r['end']+AHEAD,(nxt or 1e9)+6))
def clip(g,r,nxt,A,TM):
    w=window(r,nxt);L=[f for f in chain(g,w,A,TM) if f['n']>=6];D=[]
    for i,f in enumerate(L):
        q=dict(t0=round(w['start']+f['t0'],2),t1=round(w['start']+f['t1'],2),n=int(f['n']),x0=round(float(f['x0']),1),y0=round(float(f['y0']),1),x1=round(float(f['x1']),1),y1=round(float(f['y1']),1),Z=round(float(f['Z']),1) if np.isfinite(f['Z']) else None,res=round(float(f['res']),1))
        q['f1']=int(f['f1'])
        D.append(q)
    return D
if __name__=='__main__':
    for g in sys.argv[2:]:
        n=g.split()[1];A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));AL=sorted(state(g)['rallies'],key=lambda r:r['start']);out={}
        for i,r in enumerate(AL):
            if r['status']=='notrally':continue
            out[r['id']]=clip(g,r,next((q['start'] for q in AL[i+1:] if q['status']!='notrally'),None),A,TM)
        json.dump(out,open(f'{sys.argv[1]}/f{n}.json','w'));print(g,len(out),flush=True)
