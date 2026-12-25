import cv2,sys,numpy as np
from ball import *
O=sys.argv[1];rows=[];cap=cv2.VideoCapture(str(B/'sessions/Game 1/proxy.mp4'));S={r['id']:r for r in state('Game 1')['rallies']}
for a in sys.argv[2:]:
    i,t0,t1=a.split(',');ims=[]
    for t in np.linspace(float(t0),float(t1),10):
        cap.set(0,(S[i]['start']+t)*1000);ok,f=cap.read();f=cv2.resize(f[60:620],(440,192),interpolation=cv2.INTER_AREA);cv2.putText(f,f'{i} +{t:.2f}',(4,14),0,.45,(0,255,255),1);ims.append(f)
    rows+=[np.hstack(ims[:5]),np.hstack(ims[5:])]
cv2.imwrite(O+'/strip.jpg',np.vstack(rows))
