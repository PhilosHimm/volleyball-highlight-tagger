"""VolleyVision at the likeliest endings of each clip. Run: see.py <dir with f/w files> <game number> <part> <parts> [--marked]
Writes v<N>_<part>.json: {clip: {flight number: {action: score}}}. Picks up where it stopped."""
import sys,json,time,cv2,numpy as np
from pathlib import Path
from ending import *;import vv
def look(cap,t,x,y,S=440):
    best={}
    for off in (-.05,.03):
        cap.set(0,(t+off)*1000);ok,im=cap.read()
        if not ok:continue
        x0=int(np.clip(x-S/2,0,1280-S));y0=int(np.clip(y-S*.35,0,720-S))
        for a,s,bx0,_,bx1,by1 in (q for q in vv.find(im[y0:y0+S,x0:x0+S],.2,4)):
            h=by1-_
            if max(0,abs((bx0+bx1)/2+x0-x)-(bx1-bx0)/2)<.4*h:best[a]=max(best.get(a,0),round(s,2))
    return best
if __name__=='__main__':
    O=Path(sys.argv[1]);n,part,parts=map(int,sys.argv[2:5]);K={r['id']:r for r in json.loads((B/G[n]/'state.json').read_text(encoding='utf-8'))['rallies']}
    F=json.loads((O/f'f{n}.json').read_text());W=json.loads((O/f'w{n}.json').read_text());rate=ours(W,rough(F,K));ids=list(F)[part::parts];f=O/f'v{n}_{part}.json'
    if '--marked' in sys.argv:from marked import END;ids=list(END[n]);f=O/f'vm{n}.json'
    out=json.loads(f.read_text()) if f.exists() else {};cap=cv2.VideoCapture(str(B/G[n]/'proxy.mp4'));t0=time.time();new=0
    for i in ids:
        if i in out:continue
        L=F[i];C=candidates(L,W,rate);out[i]={C[k]['i']:look(cap,L[C[k]['i']]['t1'],L[C[k]['i']]['x1']*12.8,L[C[k]['i']]['y1']*7.2) for k in likely(C)};new+=1
        if new%10==0:f.write_text(json.dumps(out))
    f.write_text(json.dumps(out));print(G[n],part,len(out),'of',len(ids),round(time.time()-t0),'s',flush=True)
