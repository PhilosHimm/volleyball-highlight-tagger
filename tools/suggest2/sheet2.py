import pickle,glob,cv2,numpy as np,sys
D=[x for f in sorted(glob.glob(sys.argv[1]+'/cache_*.pkl')) for x in pickle.load(open(f,'rb'))];r=[]
for x in D:
    im=x['C'][0][0][:,60:340].copy();cv2.circle(im,(140,60),5,(0,0,255),2);cv2.putText(im,f"{x['g'][5]} {x['id']} {x['truth']} {x['zb'] or 0:.0f}m",(4,334),0,.55,(0,255,255),1);r.append(cv2.resize(im,(196,238)))
while len(r)%10:r.append(r[0]*0)
cv2.imwrite(sys.argv[1]+'/contact.jpg',np.vstack([np.hstack(r[i:i+10]) for i in range(0,len(r),10)]));print(len(D))
