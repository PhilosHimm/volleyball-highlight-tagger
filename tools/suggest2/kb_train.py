"""Test the kill/block check one whole game at a time, then learn from all seven and keep it. Run: kb_train.py <folder with feat*.pkl>"""
import sys,pickle,json,numpy as np,kb;from pathlib import Path;from kb_labels import L,M
O=sys.argv[1];GN={'1':'Game 1','2':'Game 2','3':'Game 3','4':'Game 4','5':'Game 5 Quarter finals','6':'Game 6 Semi finals','7':'Game 7 Finals'};G=[];K=[];y=[];C=[];F=[];seen={}
for g,v in L.items():
    J=json.load(open(f'out/{GN[g]}.json'))['clips'];seen[GN[g]]={}
    for (k,(c,f)),a in zip(pickle.load(open(f'{O}/feat{g}.pkl','rb')).items(),v):G.append(g);K.append(k);y.append(a);C.append(c);F.append(f);seen[GN[g]][k]=[J[k]['at'],a]
for g,v in M.items():
    for (k,(c,f)),a in zip(pickle.load(open(f'{O}/more{g}.pkl','rb')).items(),v):G.append(g);K.append(k);y.append(a);C.append(c);F.append(f)
shown=np.arange(len(G))<sum(map(len,L.values()))
G=np.array(G);y=np.array(y);X=kb.rows(C,F);ok=y!='?';S=np.zeros((len(y),3));old=np.where(np.array(F)[:,-1]>0,'B','K')
for g in L:tr=(G!=g)&ok;S[G==g]=kb.judge(kb.learn(*[x[tr] for x in X],y[tr]),*[x[G==g] for x in X])
p=np.array(kb.CL)[S.argmax(1)];r=ok&(y!='X');pk=np.where(S[:,0]>S[:,1],'K','B');s=np.sort(S,1)
for n,q in (('shown clips',shown),('hidden clips',~shown)):print(n,'| kill/block old',np.mean(old[r&q]==y[r&q]).round(3),'new',np.mean(pk[r&q]==y[r&q]).round(3),'of',(r&q).sum(),'| all three old',np.mean(old[ok&q]==y[ok&q]).round(3),'new',np.mean(p[ok&q]==y[ok&q]).round(3),'of',(ok&q).sum())
print('kill/block right: old',np.mean(old[r]==y[r]).round(3),'new',np.mean(pk[r]==y[r]).round(3),'of',r.sum(),'| shown and right: old',np.mean(old[ok]==y[ok]).round(3),'of',ok.sum())
for t in (0,.2,.4,.6,.8):k=ok&shown&(p!='X')&(s[:,2]-s[:,1]>=t);print('margin',t,'shown',k.sum(),'right',np.mean(p[k]==y[k]).round(3),'wrong moments shown',np.sum(y[k]=='X'))
print('per game kill/block',{g:(int(np.sum((pk!=y)&r&(G==g))),int(np.sum(r&(G==g)))) for g in L})
pickle.dump(kb.learn(*[x[ok] for x in X],y[ok]),open('D:/volleyball/samples/netplay.pkl','wb'));Path('checked.json').write_text(json.dumps(seen))
