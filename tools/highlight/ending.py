"""Where did the point end? Ball flights say when play stops, the referee's whistle and VolleyVision help choose."""
import json,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];B=ROOT/'sessions';G={int(p.name.split()[1]):p.name for p in B.glob('Game *') if p.name.split()[1].isdigit()}
def play(f):
    """A flight that belongs to a rally, not a ball being rolled or tossed back."""
    if min(f['y0'],f['y1'])>58 or f['res']>18:return 0
    out=min(f['y0'],f['y1'])<6                                       # leaves the top of the picture
    return 1. if f['n']>=40 else .7 if f['n']>=25 else .5 if out and f['n']>=12 else 0
def ours(W,near):
    """How much each whistle pitch in this game goes with points ending: log ratio against chance, per 50 Hz. No marks used."""
    W=np.array([w for w in W if w[1]>=.12]);bins=np.arange(2200,4850,50);d=W[:,0][:,None]-np.asarray(near)[None];hit=((d>-.2)&(d<2.2)).any(1)
    dur=W[:,0].max();cover=np.zeros(int(dur*10)+60,bool)
    for t in near:cover[max(0,int(t*10-2)):int(t*10+22)]=1
    base=cover.mean();k=np.exp(-((W[:,2][:,None]-bins[None]-25)/60)**2);n=k.sum(0);h=(k*hit[:,None]).sum(0)
    r=np.log((h+3*base)/(n+3)/base);return lambda hz:float(np.interp(hz,bins+25,r))
def candidates(L,W,rate,end=None):
    """Every moment play could have stopped, with what speaks for it."""
    p=[play(f) for f in L];out=[]
    for i,f in enumerate(L):
        if p[i]<.5:continue
        t=f['t1'];land=t if f['y1']>52 else None
        j=i+1
        while j<len(L) and p[j]<.5 and L[j]['t0']-t<1.1:          # scraps right after: the ball bouncing off a block, arms or floor
            if land is None and L[j]['y1']>50:land=L[j]['t1']
            j+=1
        over=min(land,t+1.2) if land else t+.8
        before=sum(q*(g['t1']-g['t0']) for q,g in zip(p,L) if t-5<g['t1']<=t)
        after=sum(q*(min(g['t1'],over+4)-g['t0']) for q,g in zip(p[i+1:],L[i+1:]) if g['t0']<over+4)
        gap=next((g['t0']-t for q,g in zip(p[i+1:],L[i+1:]) if q>=.5),6)
        w=max([rate(x[2])+.03*(x[3]-35) for x in W if x[1]>=.12 and -.3<x[0]-over<1.8]+[-1.])
        s=f.get('see') or {};hit=max(s.get('spike',0),s.get('block',0),s.get('serve',0))      # it often calls a hit a serve
        out.append(dict(i=i,t=t,late=0. if end is None else float(np.clip((over-end)/4,0,2)),over=over,before=min(before,5),after=min(after,4),gap=min(gap,4),whistle=float(np.clip(w,-1,2)),hit=hit,floor=float(np.clip((f['y1']-50)/12,0,1)),bounce=float(np.clip((f['y0']-52)/10,0,1)),up=f['y1']<6 or f['y1']<f['y0']-25))
    return out
KEYS=('late','before','after','whistle','hit','floor','bounce','up')
def likely(C,k=4):
    """The endings worth a look with VolleyVision."""
    return sorted(range(len(C)),key=lambda i:-(.4*C[i]['before']-1.6*C[i]['after']+.9*C[i]['whistle']-C[i]['up']))[:k]
def rough(F,K):
    """First guess at every ending in a game, from the ball alone: used to learn the referee's pitch."""
    near=[]
    for i,L in F.items():
        c=[q for q in candidates(L,[],lambda h:0) if q['gap']>2.5 and q['before']>1.5 and q['over']>K[i]['start']]
        if c:near.append(min(c,key=lambda q:abs(q['over']-K[i]['end']+2))['over'])
    return near
