# Unseen rallies: guess, then draw the moment so a person can judge it.
from guess import *
import random
O,g,seed,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]);A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));V=str(B/'sessions'/g/'proxy.mp4');cap=cv2.VideoCapture(V)
AL=[r for r in sorted(state(g)['rallies'],key=lambda r:r['start'])];R=random.Random(seed).sample([r for r in AL if r['kind']=='auto'],n);R.sort(key=lambda r:r['start'])
lk=Looker(skip=lambda v,t:v==g and any(r['start']-3<t<r['end']+3 for r in R));rows=[];c={}
AL=[r for r in AL if r['kind']=='auto' or r in R];CH={r['id']:[f for f in chain(g,r,A,TM) if f['n']>=6] for r in R}
for r in R:
    d=decide(CH[r['id']]);
    if d and d['act']=='ace':d['server']=server(lk,cap,TM,d['f'])
    w=who(lk,cap,TM,d,A) if d else [];txt=f"{r['id']} {d['act']+' +%.1f'%d['t'] if d else 'nothing'} {w[0] if w else ''} {w[1] if w else ''}";print(g,txt,d and (d.get('ball_m'),d.get('after_m')),'len',round(r['end']-r['start'],1),flush=True)
    if d and not w:d=None;print('   -> no suggestion')
    c[d['act'] if d else None]=c.get(d['act'] if d else None,0)+1
    if not d:continue
    row=[];bx=d['x']*12.8 if d['act']!='ace' else 640
    for o in ((-30,-8,0,40,75) if d['act']!='ace' else (-20,40,130,200,280)):
        f=int(np.clip(d['f']+o,0,len(TM)-2));cap.set(0,(TM[f]-.002)*1000);im=cap.read()[1]
        if d['act']!='ace':
            if o==0:cv2.circle(im,(int(bx),int(d['y']*7.2)),16,(0,0,255),2)
            x0=int(np.clip(bx-260,0,760));im=im[130:600,x0:x0+520]
        else:im=cv2.resize(im[60:720],(912,470))[:,196:716]
        im=cv2.resize(im,(364,329),interpolation=cv2.INTER_AREA);cv2.putText(im,f'{o:+d}',(4,322),0,.45,(0,255,255),1);row.append(im)
    row=np.hstack(row);cv2.putText(row,txt.replace("'",''),(4,16),0,.55,(0,0,0),4);cv2.putText(row,txt.replace("'",''),(4,16),0,.55,(255,255,255),1);rows.append(row)
cv2.imwrite(f"{O}/fresh_{g[:6].replace(' ','')}.jpg",np.vstack(rows));print(c)
