import sys;from guess import *;import kb
O=sys.argv[1]
for g in sys.argv[2:]:
    s=g.split()[1];T=json.load(open(f'{O}/fr{s}.json'));A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'));KK={r['id']:r for r in state(g)['rallies']};R={}
    for k in T:L=[f for f in chain(g,KK[k],A,TM) if f['n']>=6];d=decide(L);z0=ball_depth(cap,TM,A,d['f']);z1=ball_depth(cap,TM,A,d['f']+26,20);lo=max(0,d['f']-150);R[k]=(kb.crops(cap,TM,d,z0),kb.flight(d,L,A[lo:d['f']+150],lo,TM,z0,z1))
    pickle.dump(R,open(f'{O}/more{s}.pkl','wb'))
