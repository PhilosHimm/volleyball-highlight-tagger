import cv2,sys,numpy as np
from ball import *
O=sys.argv[1];A=track('Game 1');s=state('Game 1');N=names();cap=cv2.VideoCapture(str(B/'sessions/Game 1/proxy.mp4'));fps=cap.get(5);print('fps',fps,'rows',len(A),'size',cap.get(3),cap.get(4),'ball max',A[:,2].max(),A[:,3].max())
R=[r for r in s['rallies'] if r['tags']];P=[]
for r in R:
    im=np.full((230,900,3),25,np.uint8);t0=max(r['start'],r['end']-12);sec=lambda t:int((t-t0)/12*900)
    for k in range(13):cv2.line(im,(k*75,0),(k*75,230),(55,55,55),1)
    q=A[int(t0*fps):int(r['end']*fps)]
    for f,v,x,y,_ in q:
        if v:
            cv2.circle(im,(sec(f/fps),int(y/1080*225)),1,(80,220,255),-1);cv2.circle(im,(sec(f/fps),int(x/1920*225)),1,(255,140,60),-1)
    cv2.putText(im,f"{r['id']} {N[r['tags'][0]['player']]} {r['tags'][0]['action']} from {t0:.1f}",(5,14),0,.45,(255,255,255),1);P.append(im)
P+= [np.zeros_like(P[0])]*(-len(P)%2)
cv2.imwrite(O+'/ball.jpg',np.vstack([np.hstack(P[i:i+2]) for i in range(0,len(P),2)]))
