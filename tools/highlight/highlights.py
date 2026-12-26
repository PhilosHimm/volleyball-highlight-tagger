"""Cut each rally down to its highlight: the build-up and the play that ends the point.

    highlights.py learn DIR          learn how to pick an ending from the marked clips (DIR holds f/w/v<N>.json and the clips as they were marked, s<N>.json)
    highlights.py find "GAME" ...    look at the ball, whistles and VolleyVision, and save sections to highlights.json
    highlights.py make "GAME" [FILE]   the same, then set them on a newly prepared video that has no tags yet (FILE: state.json unless named)
"""
import sys,json,time,cv2,numpy as np
from pathlib import Path
from ending import *
HERE=Path(__file__).resolve().parent;WEIGHTS=HERE/'weights.json'
LEAD,TAIL,DOUBT=6.0,1.4,.25      # seconds shown before and after the point is over; endings at least this likely are all kept in
def full(r):return r.get('full') or [r['start'],r['end']]
def table(C):return np.array([[float(c[k]) for k in KEYS] for c in C])
def chances(C,w):z=table(C)@np.array([w[k] for k in KEYS]);p=np.exp(z-z.max());return p/p.sum()
def reach(C,b,still=3.):
    """Endings after the rally was first thought to be over only count while play runs straight on."""
    keep=[c for c in C if c['over']<=b+1];last=keep[-1] if keep and keep[-1]['over']>b-3.5 else None
    for c in C[len(keep):]:
        if last is None or last['gap']>=still:break
        keep.append(c);last=c
    return keep
def section(r,L,W,rate,w,length):
    """[start, end, point over, how sure] for the highlight in one rally, or None when no play was seen."""
    a,b=full(r);C=reach([c for c in candidates(L,W,rate,b) if c['over']>a+1],b)
    if not C:return None
    p=chances(C,w);k=int(p.argmax());use=[k]+[j for j in range(len(C)) if p[j]>=DOUBT];T=[C[j]['over'] for j in use]
    s=max(min(T)-LEAD,min(a,min(T)-3),0);e=min(max(T)+TAIL,length)
    return [round(s,2),round(e,2),round(max(T),2),round(float(p[abs(np.array([c['over'] for c in C])-C[k]['over'])<.9].sum()),2)]
def learn(D):
    from marked import END,FRESH
    from scipy.optimize import minimize
    T=[]
    for n in G:
        K={r['id']:dict(r,end=full(r)[1],start=full(r)[0]) for r in json.loads((D/f's{n}.json').read_text(encoding='utf-8'))['rallies']}
        F=json.loads((D/f'f{n}.json').read_text());W=json.loads((D/f'w{n}.json').read_text());rate=ours(W,rough(F,K));V={}
        for f in sorted(D.glob(f'v{n}_*.json'))+[D/f'vm{n}.json']:V.update(json.loads(f.read_text()))
        for i,o in {**{k:v[1] for k,v in END[n].items()},**FRESH[n]}.items():
            C=candidates([dict(f,see=V.get(i,{}).get(str(j),{})) for j,f in enumerate(F[i])],W,rate,K[i]['end']);T.append((table(C),np.array([abs(c['over']-K[i]['end']-o)<.9 for c in C])))
    def loss(w):
        l=.15*(w**2).sum()
        for X,y in T:
            if y.any():z=X@w;p=np.exp(z-z.max());l-=np.log(p[y].sum()/p.sum()+1e-9)
        return l
    w=dict(zip(KEYS,minimize(loss,np.zeros(len(KEYS))).x.round(3).tolist()));WEIGHTS.write_text(json.dumps(w));print(len(T),'marked clips',w)
def find(name,say=print,flights=None,whist=None,seen=None,file='state.json'):
    """Saves {clip: [start, end, point over, how sure]} next to the video's tags. Nothing in the tags changes."""
    d=B/name;st=json.loads((d/file).read_text(encoding='utf-8'));R=sorted((dict(r,start=full(r)[0],end=full(r)[1]) for r in st['rallies'] if r['status']!='notrally'),key=lambda r:r['start']);t0=time.time()
    if flights is None:
        import touch;A=touch.track(name);TM=np.array(touch.frame_times(d/'proxy.mp4'))
        flights={r['id']:touch.clip(name,r,R[i+1]['start'] if i+1<len(R) else None,A,TM) for i,r in enumerate(R)}
    if whist is None:
        import whistle;whist=whistle.whistles(whistle.sound(d/'proxy.mp4'))
    near=rough(flights,{r['id']:r for r in R});rate=ours(whist,near) if near and any(x[1]>=.12 for x in whist) else (lambda hz:-1.)
    if seen is None and not (ROOT/'models/volleyvision/actions.xml').exists():say('  VolleyVision is not installed, using the ball and whistles only');seen={}
    if seen is None:
        import see;cap=cv2.VideoCapture(str(d/'proxy.mp4'));seen={}
        for i,r in enumerate(R):
            L=flights[r['id']];C=candidates(L,whist,rate)
            seen[r['id']]={str(C[k]['i']):see.look(cap,L[C[k]['i']]['t1'],L[C[k]['i']]['x1']*12.8,L[C[k]['i']]['y1']*7.2) for k in likely(C)}
            if i%20==19:say(f'  {i+1} of {len(R)} highlights',flush=True)
    w=json.loads(WEIGHTS.read_text());out={}
    for r in R:
        s=section(r,[dict(f,see=seen.get(r['id'],{}).get(str(j),{})) for j,f in enumerate(flights[r['id']])],whist,rate,w,st['duration'])
        if s:out[r['id']]=s
    (d/'highlights.json').write_text(json.dumps(out));say(f'{name}: {len(out)} of {len(R)} rallies cut to a highlight, {time.time()-t0:.0f}s',flush=True);return out
def cut(rallies,H,ideas=None,keep=()):
    """New list of rallies with start and end set to the highlight; `full` keeps the whole rally. Tags and clips in `keep` stay as they are.
    A rally that runs on into the next one is joined to it, so one point gives one highlight. Returns (rallies, joined)."""
    ideas={} if ideas is None else ideas;R=sorted((dict(r) for r in rallies),key=lambda r:full(r)[0]);joined=[]
    free=lambda r:r['status']=='todo' and not r['tags'] and r['id'] not in keep and r['kind'] in ('auto','maybe')
    for i,r in enumerate(R):
        h=H.get(r['id']);n=next((q for q in R[i+1:] if q['status']!='notrally'),None)
        if h and n and h[2]>full(n)[0]+2 and free(r) and free(n) and full(n)[0]-full(r)[1]<2.5:
            n['full']=[full(r)[0],full(n)[1]];joined.append((r['id'],n['id']))
            if r['kind']=='auto':n['kind']='auto'
            if r['id'] in ideas and n['id'] not in ideas:ideas[n['id']]=ideas[r['id']]
            ideas.pop(r['id'],None)
    gone={a for a,_ in joined};R=[r for r in R if r['id'] not in gone]
    for r in R:
        if r['status']=='notrally' or r['id'] in keep or r['kind']=='manual':continue
        a,b=full(r);h=H.get(r['id']);r['start'],r['end']=(h[0],h[1]) if h else (round(max(a,b-8),2),b);r['full']=[min(a,r['start']),max(b,r['end'])]
    return sorted(R,key=lambda r:r['start']),joined
if __name__=='__main__':
    sys.path[:0]=[str(HERE)]
    if sys.argv[1]=='learn':learn(Path(sys.argv[2]))
    elif sys.argv[1]=='make':
        g=sys.argv[2];n=sys.argv[3] if len(sys.argv)>3 else 'state.json';H=find(g,file=n);f=B/g/n;st=json.loads(f.read_text(encoding='utf-8'))
        if any(r['tags'] or r['status']!='todo' for r in st['rallies']):raise SystemExit('This video already has tags, so nothing was changed.')
        st['rallies'],J=cut(st['rallies'],H);f.write_text(json.dumps(st,indent=1,ensure_ascii=False),encoding='utf-8')
    else:
        for g in sys.argv[2:]:find(g)
