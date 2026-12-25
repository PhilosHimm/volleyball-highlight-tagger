import sys;from guess import *;import kb
O=sys.argv[1]
for g in sys.argv[2:]:
    D=pickle.load(open(f'{O}/kb{g.split()[1]}.pkl','rb'));TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'));R={}
    for k,q in D.items():R[k]=(kb.crops(cap,TM,q['d'],q['z0']),kb.flight(q['d'],q['L'],q['A'],q['lo'],TM,q['z0'],q['z1']))
    pickle.dump(R,open(f"{O}/feat{g.split()[1]}.pkl",'wb'));print(g,len(R))
