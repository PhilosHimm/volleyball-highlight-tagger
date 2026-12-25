import cv2,sys,numpy as np,players as P
r=[]
for c in P.C:
    k=[s for s,y in zip(P.S,P.y) if y==c];k=[k[i] for i in np.linspace(0,len(k)-1,9).astype(int)];q=np.hstack([cv2.resize(cv2.imread(f"D:/volleyball/samples/img/{s['id']}.jpg"),(90,180)) for s in k]);cv2.putText(q,c,(4,14),0,.5,(0,255,255),1);r.append(q)
cv2.imwrite(sys.argv[1]+'/key.jpg',np.vstack(r))
