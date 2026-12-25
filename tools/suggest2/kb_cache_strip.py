import cv2,numpy as np
def strip(cap,TM,A,d,z0,name):
    z=z0 or np.clip(d['Z'],3,13)*1.1;W=int(np.clip(1750/np.clip(z,3.5,14)*1.35,230,560));x=int(d['x']*12.8);y=int(d['y']*7.2);x0=int(np.clip(x-W/2,0,1280-W));y0=int(np.clip(y-W*.3,0,720-W));row=[]
    for o in (-30,-14,-6,-2,2,6,14,30):
        f=int(np.clip(d['f']+o,1,len(TM)-2));cap.set(0,(TM[f]-.002)*1000);im=cap.read()[1];q=[(int(a[2]/1.5),int(a[3]/1.5)) for a in A[max(0,f-7):f+1] if a[1]>0]
        for p in q[:-1]:cv2.circle(im,p,2,(0,0,255),-1)
        row.append(cv2.resize(im[y0:y0+W,x0:x0+W],(230,230),interpolation=cv2.INTER_AREA))
    cv2.putText(row[0],name,(4,18),0,.55,(0,255,255),2);return np.hstack(row)
