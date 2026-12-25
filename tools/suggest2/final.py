# Blind check: pictures go in one file, guesses in another.
import random;from guess import *;from top import *
O,g,part,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
src=open('exp.py').read();sys.argv=['x',O];exec(src[:src.index("print('plus")].split("for lam in")[0].replace("print(","(lambda *a:None)("),globals())
exec(src[src.index("def old(d):"):src.index("for d in D:d['old']")].replace("sf(","soft0("),globals())
import guess as G;soft0=G.soft
X=list(SX);y=list(Sy);w=[1.]*len(X)
for d in D:
    q=[z[C.index(d['truth'])]*np.exp(-((x+22)/45)**2-((yy-46)/25)**2) for z,(o,x,yy) in zip(d['Z'],d['pos'])];h=[d['F'][i] for i in np.argsort(q)[-9:]]
    X+=d['E']+h;y+=['empty']*len(d['E'])+[d['truth']]*9;w+=[1.]*len(d['E'])+[4.]*9
y=np.array(y);w=np.array(w);A0,st=pack(X);cn={c:w[y==c].sum() for c in C};v=w/np.array([cn[a] for a in y]);v/=v.sum();mu=v@A0;Bm=A0-mu;b=v@np.array([[a==c for c in C] for a in y],float);W=Bm.T@np.linalg.solve(Bm@Bm.T+.2*np.diag(1/(v*len(v))),np.array([[a==c for c in C] for a in y],float)-b)
A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'));AL=sorted(state(g)['rallies'],key=lambda r:r['start'])
R=random.Random(5).sample([r for r in AL if r['kind']=='auto'],28)[part::2][:n];lk=Looker(skip=lambda v,t:v==g and any(r['start']-3<t<r['end']+3 for r in R));rows=[];res=[]
for r in R:
    d=decide(chain(g,r,A,TM))
    if not d:res.append((r['id'],None));continue
    if d['act']=='ace':
        d['server']=server(lk,cap,TM,d['f']);w0=who(lk,cap,TM,d,A);res.append((r['id'],'ace',w0[:3]));row=[]
        for o in (-15,130,210,290):cap.set(0,(TM[min(d['f']+o,len(TM)-2)]-.002)*1000);im=cap.read()[1];row.append(cv2.resize(im[170:],(400,340)))
        cv2.putText(row[0],f"{r['id']} ace",(4,20),0,.7,(0,255,255),2);rows.append(cv2.resize(np.hstack(row),(960,204),interpolation=cv2.INTER_AREA));continue
    zb=ball_depth(cap,TM,A,d['f'])
    if d['act']=='block':
        za=ball_depth(cap,TM,A,d['f']+26,20)
        if za and zb and za<.82*zb:res.append((r['id'],None,'their hit'));continue
    Zc=np.clip(zb or np.clip(d['Z'],3,13)*1.1,3.5,14);H=1750/Zc;bx,by=d['x']*12.8,d['y']*7.2;q=dict(d=d,Zc=Zc,P={o:lk.look(cap,TM,d['f']+o) for o in (-40,-26,-13,0,13,26,40,55)});S=np.zeros(len(names));row=[]
    for o in (-3,0,3):
        cap.set(0,(TM[d['f']+o]-.002)*1000);im=cap.read()[1];lt=light(im);im=cv2.warpAffine(im,np.float32([[200/H,0,200-bx*200/H],[0,200/H,60-by*200/H]]),(400,340),flags=cv2.INTER_AREA)
        if o==0:row.append(im.copy())
        F=[];pos=[(x,yy) for x in XS for yy in YS]
        for x,yy in pos:F.append(feat(grab(im,200+x,60+yy,200),lt))
        for z,(x,yy) in zip((pack(F,st)[0]-mu)@W+b,pos):e=np.exp((z-z.max())*5);e/=e.sum();S+=np.exp(-((x+22)/34)**2-((yy-46)/22)**2)*e[ix]*max(0,z[ix].max())**2
    S=S/S.sum()+old(q);k=np.argsort(-S)[:3];res.append((r['id'],d['act'],[(str(names[i]),round(float(S[i]),2)) for i in k]))
    for o in (30,70,130):cap.set(0,(TM[min(d['f']+o,len(TM)-2)]-.002)*1000);im=cap.read()[1];x0=int(np.clip(bx-280,0,720));row.append(cv2.resize(im[190:190+476,x0:x0+560],(400,340)))
    cv2.putText(row[0],f"{r['id']} {d['act']}",(4,20),0,.7,(0,255,255),2);rows.append(cv2.resize(np.hstack(row),(960,204),interpolation=cv2.INTER_AREA))
cv2.imwrite(f'{O}/blind{part}.jpg',np.vstack(rows));json.dump(res,open(f'{O}/blind{part}.json','w'));sys.stdout.write(f'{len(rows)} drawn of {len(R)}\n')
