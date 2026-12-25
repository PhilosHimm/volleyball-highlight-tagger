import sys,random;from guess import *;from truth import T;from publish import keep
part=int(sys.argv[2]);G=['Game 1','Game 2','Game 3','Game 5 Quarter finals','Game 6 Semi finals','Game 7 Finals'];rows=[]
for g in G[part::3]:
    C=json.load(open(f'out/{g}.json'))['clips'];K={r['id']:r for r in state(g)['rallies']};c=[k for k,v in C.items() if keep(v) and v['action']!='ace' and k not in T.get(g,{}) and not K[k]['tags']]
    A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'))
    for k in random.Random(11).sample(c,4):
        d=decide(chain(g,K[k],A,TM));row=[]
        for o in (0,14,60):
            cap.set(0,(TM[min(d['f']+o,len(TM)-2)]-.002)*1000);im=cap.read()[1];x,y=int(d['x']*12.8),int(d['y']*7.2);x0=int(np.clip(x-210,0,1280-420));y0=int(np.clip(y-60,0,720-420))
            if o==0:cv2.circle(im,(x,y),14,(0,0,255),2)
            row.append(cv2.resize(im[y0:y0+420,x0:x0+420],(300,300)))
        cv2.putText(row[0],f"{g[:6]} {k} {d['act']}",(4,18),0,.55,(0,255,255),2);rows.append(np.hstack(row))
cv2.imwrite(f'{sys.argv[1]}/b2_{part}.jpg',np.vstack(rows))
