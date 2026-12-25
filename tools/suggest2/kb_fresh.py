"""Fresh check: strips of hidden, never-labelled kill/block moments, answers kept in a separate file."""
import sys,random;import suggest_all as SA;from suggest_all import *;import kb_cache_strip as ks
O=sys.argv[1]
for g in sys.argv[2:]:
    C=json.load(open(f'out/{g}.json'))['clips'];K={r['id']:r for r in state(g)['rallies']};c=[k for k,v in C.items() if v and v.get('action') in('kill','block') and .55<=v['scores'][0][1]<.85 and k in K];c=random.Random(8).sample(c,min(5,len(c)))
    A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'));cap=cv2.VideoCapture(str(B/'sessions'/g/'proxy.mp4'));rows=[];ans={}
    for k in c:L=[f for f in chain(g,K[k],A,TM) if f['n']>=6];d=decide(L);ans[k]=(d['act'],netplay(cap,TM,A,L,d));rows.append(ks.strip(cap,TM,A,d,ball_depth(cap,TM,A,d['f']),f'G{g.split()[1]} {k}'))
    s=g.split()[1];cv2.imwrite(f'{O}/fr{s}.jpg',np.vstack(rows),[1,88]);json.dump(ans,open(f'{O}/fr{s}.json','w'));print(g,len(c),flush=True)
