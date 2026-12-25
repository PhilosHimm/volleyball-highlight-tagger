from guess import *
O=sys.argv[1];g='Game 1';A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'));lk=Looker(hide=g);rows=[]
for i in sys.argv[2:]:
    r=[r for r in state(g)['rallies'] if r['id']==i][0];d=decide(chain(g,r,A,TM));row=[];bx,by=d['x']*12.8,d['y']*7.2
    for o in (-40,-26,-13,0,13,26,40):
        P=lk.look(cap,TM,d['f']+o);cap.set(0,(TM[d['f']+o]-.002)*1000);im=cap.read()[1]
        for p in P:
            b=p['b'].astype(int);h=b[3]-b[1];c=lk.P.C[p['z'].argmax()]
            if h<120:continue
            cv2.rectangle(im,b[:2].tolist(),b[2:].tolist(),(80,255,80),1);cv2.putText(im,f"{c[:4]}{p['z'].max():.1f} {1750/h:.0f}m",(int(b[0]),int(b[1])+12),0,.42,(0,255,255),1)
        cv2.circle(im,(int(bx),int(by)),9,(0,0,255),2);x0=int(np.clip(bx-190,0,900));y0=int(np.clip(by-90,0,320));c=im[y0:y0+400,x0:x0+380].copy();cv2.putText(c,f"{i} {o:+d} Z{d['Z']:.1f}",(4,394),0,.5,(255,255,255),1);row.append(c)
    rows.append(np.hstack(row))
cv2.imwrite(O+'/miss.jpg',np.vstack(rows))
