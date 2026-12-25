import cv2,sys,json,pickle,time
sys.path[:0]=['D:/volleyball/tagger'];from prepare import frame_times
from ball import *;from flights import *;from look import *;import players as P
import samples as SM
from samples import RavelVBOpenVINO,REPO,decode_batch
O=sys.argv[1];s=state('Game 1');N=names();A=track('Game 1');TM=np.array(frame_times(B/'sessions/Game 1/proxy.mp4'))
model=RavelVBOpenVINO(REPO/'ov/RAVEL-VB-013-9f.xml',0,'LATENCY','CPU')
def scan(r):
    i0,i1=np.searchsorted(TM,[r['start']-1.5,r['end']+.5]);a=A[i0:i1];a=a[a[:,1]>0];F=a[:,0].astype(int);T=touches(F,a[:,2],a[:,3])
    cap=cv2.VideoCapture(str(B/'sessions/Game 1/proxy.mp4'));lo=max(0,i0-30);cap.set(0,TM[lo]*1000);ok=cap.grab();k=int(np.abs(TM-cap.get(0)/1000).argmin())
    need={}
    for t in T:
        for o in (-20,0,20):
            for d in range(-4,5):need.setdefault(t['f']+o+d,[]).append(1)
    fr={};last=max(need)
    while ok and k<=last:
        if k in need:fr[k]=cap.retrieve()[1]
        ok=cap.grab();k+=1
    for t in T:
        t['t']=float(TM[min(t['f'],len(TM)-1)]);t['who']={}
        for o in (-20,0,20):
            fs=[fr.get(t['f']+o+d) for d in range(-4,5)]
            if any(f is None for f in fs):continue
            out=decode_batch(model.infer(np.stack([model.preprocess(f) for f in fs])[None])[0],.35,model.ball_width,model.ball_height)[0]
            t['who'][o]=[dict(slot=p['frame_slot'],q=p['track_id'],b=[v*w for v,w in zip(p['bbox_xyxy_norm'],(1280,720)*2)],touch=p.get('touch_score',p.get('touch',0)),act=p.get('action_score',0),sc=p['score']) for p in out if p['class_name']=='player']
            for p in t['who'][o]:
                if p['slot'] in (0,4,8):p['px']=person(fs[p['slot']],p['b'])
            t.setdefault('light',light(fs[4]))
        t['img']=fr.get(t['f'])
    return dict(r=r,T=T)
if __name__=='__main__':
    t0=time.time();D=[scan(r) for r in s['rallies'] if r['tags']];pickle.dump(D,open(O+'/scan.pkl','wb'));print(round(time.time()-t0),'s')
    for d in D:
        g=d['r']['tags'][0];print(d['r']['id'],N[g['player']],g['action'],[(t['kind'][0],round(t['t']-d['r']['start'],1),int(t['x']/19.2),int(t['y']/10.8),t['n']) for t in d['T']])
