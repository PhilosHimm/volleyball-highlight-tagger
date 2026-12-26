"""VolleyVision actions on a picture: [(action, score, x1,y1,x2,y2)], in the picture's own pixels."""
import sys;sys.modules['openvino_telemetry']=None   # OpenVINO works without it, and nothing is reported to Intel or Google
import numpy as np,cv2,openvino as ov
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
NAMES=('block','defense','serve','set','spike');_m={}
def net(threads=0):
    if 'm' not in _m:
        c=ov.Core();cfg={'PERFORMANCE_HINT':'LATENCY'}
        if threads:cfg['INFERENCE_NUM_THREADS']=threads
        _m['m']=c.compile_model(ROOT/'models/volleyvision/actions.xml','CPU',cfg)
    return _m['m']
def box(im,N=640):
    h,w=im.shape[:2];s=N/max(h,w);r=cv2.resize(im,(round(w*s),round(h*s)));o=np.full((N,N,3),114,np.uint8);y,x=(N-r.shape[0])//2,(N-r.shape[1])//2;o[y:y+r.shape[0],x:x+r.shape[1]]=r;return o,s,x,y
def find(im,low=.25,threads=0):
    o,s,x,y=box(im);p=net(threads)(o[None,:,:,::-1].transpose(0,3,1,2).astype('f4')/255)[0][0];k=p[4:].argmax(0);c=p[4:].max(0);i=np.where(c>=low)[0]
    if not len(i):return []
    b=p[:4,i].T;b=(b-[x,y,x,y])/s;c=c[i];k=k[i];keep=cv2.dnn.NMSBoxesBatched(np.c_[b[:,:2],b[:,2:]-b[:,:2]].tolist(),c.tolist(),k.tolist(),low,.6)
    return [(NAMES[k[j]],float(c[j]),*map(float,b[j])) for j in np.array(keep).ravel()]
