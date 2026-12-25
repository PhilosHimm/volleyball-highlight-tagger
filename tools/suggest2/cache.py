from guess import *;from truth import T
O=sys.argv[1]
for g in sys.argv[2:]:
    A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'));AL={r['id']:r for r in state(g)['rallies']};R=[AL[i] for i in T[g]]
    lk=Looker(skip=lambda v,t:v==g and any(r['start']-3<t<r['end']+3 for r in R));out=[]
    for r in R:
        d=decide(chain(g,r,A,TM));zb=ball_depth(cap,TM,A,d['f']);Zc=np.clip(zb or np.clip(d['Z'],3,13)*1.1,3.5,14);H=1750/Zc;bx,by=d['x']*12.8,d['y']*7.2
        P={o:[dict(b=p['b'],z=p['z']) for p in lk.look(cap,TM,d['f']+o)] for o in (-40,-26,-13,0,13,26,40,55)};C={}
        for o in (-6,-3,0,3,6):
            cap.set(0,(TM[d['f']+o]-.002)*1000);im=cap.read()[1];M=np.float32([[200/H,0,200-bx*200/H],[0,200/H,60-by*200/H]]);C[o]=(cv2.warpAffine(im,M,(400,340),flags=cv2.INTER_AREA),light(im))
        out.append(dict(g=g,id=r['id'],truth=T[g][r['id']],d=d,zb=zb,Zc=Zc,P=P,C=C,t=(r['start'],r['end'])))
    pickle.dump(out,open(f"{O}/cache_{g[:6].replace(' ','')}.pkl",'wb'));print(g,len(out),flush=True)
