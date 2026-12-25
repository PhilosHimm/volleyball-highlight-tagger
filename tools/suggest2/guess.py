"""Suggest who and what for a clip: the last thing your side did before the rally ended."""
import sys,json,pickle,time,cv2,numpy as np
sys.path[:0]=['D:/volleyball/tagger']
from ball import *;from depth import chain;from prepare import frame_times;from look import *
NEAR=11.2;AIR=.8
def side(f):
    if not np.isfinite(f['Z']) or f['n']<(8 if f['y0']<9 else 12) or f['res']>(18 if f['n']>=50 else 14):return None
    return 'near' if f['Z']<NEAR else 'far'
def speed(f):return abs(f['x1']-f['x0'])/max(.05,f['t1']-f['t0'])      # sideways, % of the picture per second
def our_serve(L):
    """The flight that comes in over the camera from behind: a serve by your side."""
    for i,f in enumerate(L):
        if f['y0']<9 and f['n']>=25 and f['y1']-f['y0']>22 and (not np.isfinite(f['Z']) or f['Z']>18) and f['t0']>1:return i
        if f['n']>=40 and f['t0']>1 and f['y0']>=9:return None      # rally already going
    return None
def decide(L):
    """Returns (action, time in clip, x%, y%, how sure 0-1) or None."""
    L=[f for f in L if f['n']>=6];serve=our_serve(L)
    kill=None;block=None
    for i,f in enumerate(L):
        nx=L[i+1] if i+1<len(L) else None;gap=nx['t0']-f['t1'] if nx else 9
        if side(f)=='near' and (f['n']>=25 or (f['y0']<9 and f['n']>=8 and f['t1']-f['t0']<.7)) and f['y1']<40 and f['y1']>5 and speed(f)<45:
            again=nx and gap<.35 and side(nx)=='near' and nx['n']>=30 and nx['y1']<50 and speed(nx)<38      # still being passed around on your side
            up=nx and gap<.35 and nx['y1']<9 and nx['n']<45                                 # set or bump straight up out of view
            if not again and not up:kill=(i,f)
        if side(f)=='far' and f['n']>=30 and f['Z']<14.5 and f['y1']<38 and nx and gap<.45 and nx['n']<60 and nx['y1']>nx['y0']:block=(i,f)
    if block and (not kill or block[0]>kill[0]):i,f=block;return dict(act='block',t=f['t1'],x=f['x1'],y=f['y1'],f=f['f1'],Z=f['Z'],i=i)
    if kill:i,f=kill;return dict(act='kill',t=f['t1'],x=f['x1'],y=f['y1'],f=f['f1'],Z=f['Z'],i=i)
    if serve is not None:
        f=L[serve]
        if not any(side(g)=='near' and g['n']>=40 and g['y1']<50 for g in L[serve+1:]):return dict(act='ace',t=f['t0'],x=f['x0'],y=f['y0'],f=f['f0'],i=serve)
    return None
class Looker:
    def __init__(self,skip=None):
        """skip: a function (video, seconds) -> True for labelled screenshots that must not be learned from."""
        import players as P
        from samples import RavelVBOpenVINO,REPO,decode_batch
        self.P=P;self.model=RavelVBOpenVINO(REPO/'ov/RAVEL-VB-013-9f.xml',0,'LATENCY','CPU');self.dec=decode_batch;self.ST=[]
        t=np.array([not(skip and skip(q['video'],q['t'])) for q in P.S]);X=[]
        for k in ('hist','mean','hog'):
            A=np.array([f[1][k] for f in P.F]);m=A.mean(0);s=np.sqrt(((A-m)**2).sum(1).mean());self.ST.append((k,m,s));X.append((A-m)/s)
        self.fit=P.fit(np.hstack(X)[t],P.y[t],P.C,.03)
    def name(self,px,lt):
        f=features(px,lt);x=np.concatenate([(f[k]-m)/s for k,m,s in self.ST]);mu,A,m0=self.fit;return (x-mu)@A+m0
    def look(self,cap,TM,f):
        """Everyone near the camera's side around frame f: box and name scores."""
        f=int(np.clip(f,5,len(TM)-6));cap.set(0,(TM[f-4]-.002)*1000);fs=[]
        for _ in range(9):
            ok,im=cap.read()
            if ok:fs.append(im)
        if len(fs)<9:return []
        out=self.dec(self.model.infer(np.stack([self.model.preprocess(x) for x in fs])[None])[0],.25,self.model.ball_width,self.model.ball_height)[0]
        lt=light(fs[4]);R=[]
        for p in out:
            if p['class_name']!='player' or p['frame_slot'] not in (4,):continue
            b=np.array([v*w for v,w in zip(p['bbox_xyxy_norm'],(1280,720)*2)]);px=person(fs[4],b)
            if px is not None:R.append(dict(b=b,z=self.name(px,lt)))
        return R
def ball_depth(cap,TM,A,f0,before=16):
    """Distance in metres from how big the ball looks just before the touch (a volleyball is 21 cm)."""
    pos={int(a[0]):(a[2]/1.5,a[3]/1.5) for a in A[max(0,f0-before):f0+1] if a[1]>0}
    if not pos:return None
    lo=min(pos);cap.set(0,(TM[lo]-.002)*1000);D=[]
    for f in range(lo,f0+1):
        ok,im=cap.read()
        if not ok:break
        if f not in pos:continue
        x,y=map(int,pos[f]);R=40
        if x<R or y<R or x>1280-R or y>720-R:continue
        c=im[y-R:y+R,x-R:x+R].astype(np.float32);bg=np.median(np.concatenate([c[:8].reshape(-1,3),c[-8:].reshape(-1,3),c[:,:8].reshape(-1,3),c[:,-8:].reshape(-1,3)]),0)
        m=(np.abs(c-bg).max(2)>45).astype(np.uint8);n,lab,st,_=cv2.connectedComponentsWithStats(m);k=lab[R-3:R+4,R-3:R+4];k=k[k>0]
        if not len(k):continue
        w,h,a=st[np.bincount(k).argmax()][2:5]
        if max(w,h)<70 and a>.5*w*h:D.append(min(w,h))
    return 210/float(np.median(D)) if len(D)>=3 else None
def soft(z):e=np.exp((z-z.max())*5);return e/e.sum()
def server(lk,cap,TM,f0):
    """Not on court when the ball was served, walks in afterwards."""
    n=len(lk.P.C);a=[];b=np.full(n,-.3)
    for o in (-20,0,20,40):
        m=np.full(n,-.3)
        for p in lk.look(cap,TM,f0+o):
            if p['b'][3]-p['b'][1]>120:m=np.maximum(m,p['z'])
        a.append(m)
    for o in (110,170,230,290):
        for p in lk.look(cap,TM,f0+o):
            if p['b'][3]-p['b'][1]>170:b=np.maximum(b,p['z'])
    return -(np.mean(a,0)+np.max(a,0))/2+.5*b
def who(lk,cap,TM,d,A=None):
    C=lk.P.C;S=np.zeros(len(C));bx,by=d['x']*12.8,d['y']*7.2;log=[]
    if d['act']=='ace':S=d['server']
    else:
        zb=ball_depth(cap,TM,A,d['f']);d['ball_m']=zb and round(zb,1);Zc=np.clip(zb or np.clip(d['Z'],3,13)*1.1,3.5,14)
        if d['act']=='block':
            za=ball_depth(cap,TM,A,d['f']+26,20);d['after_m']=za and round(za,1)
        H=1750/Zc                                                        # how tall the player should look
        for o,w in ((-40,.5),(-26,.7),(-13,.9),(0,1.2),(13,1),(26,1),(40,1),(55,.7)):
            best=[]
            for p in lk.look(cap,TM,d['f']+o):
                x0,y0,x1,y1=p['b'];h=y1-y0
                if h<135 or y1<390:continue                      # far side of the net
                dx=max(0,abs((x0+x1)/2-bx)-(x1-x0)*.3)/h;up=(y0-by)/H                       # ball above the head, in body heights
                dy=(max(0,up-.32)/.12 if abs(o)<9 else max(0,up-.55)/.3 if abs(o)<20 else 0)+max(0,-up-.45)/.3;w2=w*(2.5 if abs(o)<9 and up<.32 else 1)
                far=np.log(1750/h/Zc)/.27      # person's own distance against the ball's
                best.append((w2*np.exp(-(dx/.28)**2-dy**2-far**2),p))
            for g,p in best:S+=g*soft(p['z'])
        for o in (-4,0,4):                                               # in the air a hitter often gets no box: look where they must be
            cap.set(0,(TM[d['f']+o]-.002)*1000);ok,im=cap.read()
            if not ok:continue
            lt=light(im);Q=[]
            for c in (-.22,-.08,.08,.22):
                x=bx+c*H;q=person(im,(x-.19*H,by+.22*H,x+.19*H,by+1.22*H))
                if q is not None:Q.append(lk.name(q,lt))
            if Q:
                q=max(Q,key=lambda z:z[[i for i,c in enumerate(C) if c!='other']].max());S+=AIR*soft(q)*np.clip(q.max(),0,1)
    if d['act']=='block' and d.get('after_m') and d.get('ball_m') and d['after_m']<.82*d['ball_m']:return []      # came through to your side: their hit, not your block
    if d['act']!='ace' and max(S[i] for i,c in enumerate(C) if c!='other')<.5:return []                              # nobody of yours near the ball
    keep=[i for i,c in enumerate(C) if c!='other'];S=S[keep];o=np.argsort(-S);return [(str(C[keep[i]]),round(float(S[i]),2)) for i in o]
if __name__=='__main__':
    g=sys.argv[1];only=sys.argv[2] if len(sys.argv)>2 and sys.argv[2][0]!='-' else 'tagged';A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));N=names();cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'))
    lk=Looker(skip=(lambda v,t:v==g) if '--hide' in sys.argv else (lambda v,t:v==g and any(q['start']-3<t<q['end']+3 for q in state(g)['rallies'] if q['tags'])));t0=time.time();out=[];ok=[0]*4
    R=[r for r in state(g)['rallies'] if (r['tags'] if only=='tagged' else r['status']==only)]
    AL=sorted(state(g)['rallies'],key=lambda r:r['start']);AL=[r for r in AL if r['status']!='notrally'];CH={r['id']:[f for f in chain(g,r,A,TM) if f['n']>=6] for r in AL};SV={r['id']:our_serve(CH[r['id']]) for r in AL};ev={}
    def served(r):
        k=AL.index(r);run=[k]
        for st in (-1,1):
            j=k+st
            while 0<=j<len(AL) and SV[AL[j]['id']] is not None and abs(AL[j]['start']-AL[j-st]['end' if st>0 else 'start'])<60 and len(run)<5:run.append(j);j+=st
        for j in run:
            q=AL[j]['id']
            if q not in ev:ev[q]=server(lk,cap,TM,CH[q][SV[q]]['f0'])
        return np.mean([ev[AL[j]['id']] for j in run],0),[AL[j]['id'] for j in run]
    for r in R:
        d=decide(CH[r['id']] if r['id'] in CH else chain(g,r,A,TM))
        if d and d['act']=='ace':d['server'],d['run']=served(r)
        w=who(lk,cap,TM,d,A) if d else []
        tr=(N[r['tags'][0]['player']],r['tags'][0]['action']) if r['tags'] else ('-','-');p=w[0][0] if w else None
        ok[0]+=bool(d) and p==tr[0];ok[1]+=bool(d) and d['act']==tr[1];ok[2]+=bool(d) and (p,d['act'])==tr;ok[3]+=tr[0] in [x[0] for x in w[:2]]
        print(r['id'],*tr,'| guess',d and (d['act'],round(d['t'],1),round(d['x']),round(d['y'])),w[:3],(d or {}).get('run',''),d and (d.get('ball_m'),d.get('after_m')))
    print(len(R),'rallies: person',ok[0],'action',ok[1],'both',ok[2],'person in top two',ok[3],round(time.time()-t0),'s')
