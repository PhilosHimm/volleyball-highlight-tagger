"""Every shown kill/block moment: ball flights around the touch (pickle) and picture strips with no guess on them."""
import sys,random;from guess import *;from publish import keep
O=sys.argv[1]
for g in sys.argv[2:]:
    C=json.load(open(f'out/{g}.json'))['clips'];K={r['id']:r for r in state(g)['rallies']};c=[k for k,v in C.items() if keep(v) and v['action']!='ace' and k in K]
    random.Random(3).shuffle(c);A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'));D={};rows=[];s=g.split()[1]
    def flush(n):cv2.imwrite(f'{O}/kb{s}_{n:02}.jpg',np.vstack(rows),[1,88]);rows.clear()
    for n,k in enumerate(c):
        L=[f for f in chain(g,K[k],A,TM) if f['n']>=6];d=decide(L);lo=max(0,d['f']-150);D[k]=dict(d=d,L=L,z0=ball_depth(cap,TM,A,d['f']),z1=ball_depth(cap,TM,A,d['f']+26,20),A=A[lo:d['f']+150].copy(),TM=TM[lo:d['f']+150].copy(),lo=lo,r=K[k])
        z=D[k]['z0'] or np.clip(d['Z'],3,13)*1.1;W=int(np.clip(1750/np.clip(z,3.5,14)*1.35,230,560));x=int(d['x']*12.8);y=int(d['y']*7.2);x0=int(np.clip(x-W/2,0,1280-W));y0=int(np.clip(y-W*.3,0,720-W));row=[]
        for o in (-30,-14,-6,-2,2,6,14,30):
            f=int(np.clip(d['f']+o,1,len(TM)-2));cap.set(0,(TM[f]-.002)*1000);im=cap.read()[1]
            q=[(int(a[2]/1.5),int(a[3]/1.5)) for a in A[max(0,f-7):f+1] if a[1]>0]
            for p in q[:-1]:cv2.circle(im,p,2,(0,0,255),-1)
            row.append(cv2.resize(im[y0:y0+W,x0:x0+W],(230,230),interpolation=cv2.INTER_AREA))
        cv2.putText(row[0],f"G{s} {k}",(4,18),0,.55,(0,255,255),2);rows.append(np.hstack(row))
        if len(rows)==6:flush(n//6)
    if rows:flush(n//6)
    pickle.dump(D,open(f'{O}/kb{s}.pkl','wb'));print(g,len(c),flush=True)
