import sys;from guess import *
for g in sys.argv[1:]:
    A=track(g);TM=np.array(frame_times(B/'sessions'/g/'proxy.mp4'))
    for r in state(g)['rallies']:
        if r['status']=='notrally':continue
        L=[f for f in chain(g,r,A,TM) if f['n']>=6];d=decide(L);tag=[t['action'] for t in r['tags']]
        if (d and d['act']=='ace') or 'ace' in tag:
            i=our_serve(L);a=L[i] if i is not None else None
            print(g[:6],r['id'],r['kind'],r['status'],tag,d and d['act'],[(round(f['t0']-a['t0'],1),f['n'],round(f['y0']),round(f['y1']),round(float(f['Z']),1)) for f in L[i+1:]] if a else '-',flush=True)
