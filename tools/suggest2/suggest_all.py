"""Suggest player and action for every clip of the games named. Writes out/<game>.json; never touches tags.
Run: suggest_all.py "Game 1" "Game 2" ..."""
from guess import *;from top import *
import traceback,kb
NET=pickle.load(open("D:/volleyball/samples/netplay.pkl","rb"))      # kill, block or neither (kb_train.py)
M=pickle.load(open('D:/volleyball/samples/heads.pkl','rb'));C,names,ix=M['C'],M['names'],[M['C'].index(n) for n in M['names']]
ID={p['name']:p['id'] for p in json.load(open(B/'players.json',encoding='utf-8'))};OUT=B/'tools/suggest2/out'
def old(d):
    S=np.zeros(len(P.C));bx,by=d['d']['x']*12.8,d['d']['y']*7.2;H=1750/d['Zc']
    for o,w in ((-40,.5),(-26,.7),(-13,.9),(0,1.2),(13,1),(26,1),(40,1),(55,.7)):
        for p in d['P'][o]:
            x0,y0,x1,y1=p['b'];h=y1-y0
            if h<135 or y1<390:continue
            dx=max(0,abs((x0+x1)/2-bx)-(x1-x0)*.3)/h;far=np.log(1750/h/d['Zc'])/.27;up=(y0-by)/H
            dy=(max(0,up-.32)/.12 if abs(o)<9 else max(0,up-.55)/.3 if abs(o)<20 else 0)+max(0,-up-.45)/.3;S+=w*(2.5 if abs(o)<9 and up<.32 else 1)*np.exp(-(dx/.28)**2-dy**2-far**2)*soft(p['z'])
    S=S[[P.C.index(n) for n in names]];return S/max(.3,S.sum())

def netplay(cap,TM,A,L,d):
    """[kill, block, neither] scores for the touch: highest wins."""
    z0=ball_depth(cap,TM,A,d['f']);z1=ball_depth(cap,TM,A,d['f']+26,20);lo=max(0,d['f']-150)
    return [round(float(v),3) for v in kb.judge(NET,*kb.rows([kb.crops(cap,TM,d,z0)],[kb.flight(d,L,A[lo:d['f']+150],lo,TM,z0,z1)]))[0]]
def hitter(lk,cap,TM,A,d):
    """Scores for each player at the touch, best first; None when the ball came through from the other side."""
    zb=ball_depth(cap,TM,A,d['f'])
    if d['act']=='block':
        za=ball_depth(cap,TM,A,d['f']+26,20)
        if za and zb and za<.82*zb:return None
    Zc=np.clip(zb or np.clip(d['Z'],3,13)*1.1,3.5,14);H=1750/Zc;bx,by=d['x']*12.8,d['y']*7.2;S=np.zeros(len(names))
    q=dict(d=d,Zc=Zc,P={o:lk.look(cap,TM,d['f']+o) for o in (-40,-26,-13,0,13,26,40,55)});pos=[(x,yy) for x in M['XS'] for yy in M['YS']]
    for o in (-3,0,3):
        cap.set(0,(TM[int(np.clip(d['f']+o,1,len(TM)-2))]-.002)*1000);ok,im=cap.read()
        if not ok:continue
        lt=light(im);im=cv2.warpAffine(im,np.float32([[200/H,0,200-bx*200/H],[0,200/H,60-by*200/H]]),(400,340),flags=cv2.INTER_AREA)
        F=[feat(grab(im,200+x,60+yy,200),lt) for x,yy in pos]
        for z,(x,yy) in zip((pack(F,M['st'])[0]-M['mu'])@M['W']+M['b'],pos):e=np.exp((z-z.max())*5);e/=e.sum();S+=np.exp(-((x+22)/34)**2-((yy-46)/22)**2)*e[ix]*max(0,z[ix].max())**2
    return S/max(S.sum(),1e-9)+old(q)
if __name__=='__main__':
    lk=Looker()
    for g in sys.argv[1:]:
        t0=time.time();A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'));R={};bad=0
        AL=sorted((r for r in state(g)['rallies'] if r['status']!='notrally'),key=lambda r:r['start']);CH={r['id']:[f for f in chain(g,r,A,TM) if f['n']>=6] for r in AL};SV={k:our_serve(v) for k,v in CH.items()};ev={}
        def served(r):
            k=AL.index(r);run=[k]
            for st in (-1,1):
                j=k+st
                while 0<=j<len(AL) and SV[AL[j]['id']] is not None and abs(AL[j]['start']-AL[j-st]['end' if st>0 else 'start'])<60 and len(run)<5:run.append(j);j+=st
            for j in run:
                q=AL[j]['id']
                if q not in ev:ev[q]=server(lk,cap,TM,CH[q][SV[q]]['f0'])
            return np.mean([ev[AL[j]['id']] for j in run],0)[[lk.P.C.index(n) for n in names]],len(run)
        for n,r in enumerate(AL):
            try:
                d=decide(CH[r['id']]);e=None
                if d:
                    S,run=served(r) if d['act']=='ace' else (hitter(lk,cap,TM,A,d),0)
                    if S is not None:
                        k=np.argsort(-S);e=dict(action=d['act'],at=round(float(TM[d['f']]),2),scores=[[ID[names[i]],round(float(S[i]),3)] for i in k])
                        if d['act']!='ace':e['net']=netplay(cap,TM,A,CH[r['id']],d)
                        if d['act']=='ace':e.update(run=run,after=[[round(float(f['t0']),2),round(float(f['t1']),2),int(f['n']),round(float(f['y0'])),round(float(f['y1'])),float(np.nan_to_num(f['Z'],nan=-1).round(1)) if hasattr(f['Z'],'round') else round(f['Z'],1) if np.isfinite(f['Z']) else -1] for f in CH[r['id']][d['i']:]])
                R[r['id']]=e
            except Exception:bad+=1;R[r['id']]=dict(error=traceback.format_exc()[-300:])
            if n%10==9 or n==len(AL)-1:(OUT/(g+'.json')).write_text(json.dumps(dict(start=[AL[0]['start']],clips=R)));print(g,n+1,'of',len(AL),round(time.time()-t0),'s',bad,'errors',flush=True)
