"""Turn scan results (out/<game>.json) into suggestions for the page: two names and an action, weak guesses left out.
Run: publish.py <sessions folder> [--write]. Tags and rallies are never changed."""
import json,sys
from pathlib import Path
from collections import Counter
CLEAR=.4                       # kill, block or neither: how far the best answer must lead (92% right on games it had not learned from)
SURE=.85                       # kills and blocks below this were mostly the wrong moment in the blind check
CHECKED=json.loads((Path(__file__).parent/'checked.json').read_text()) if (Path(__file__).parent/'checked.json').exists() else {}
def keep(v):
    if not v or 'scores' not in v:return False
    if v['action']!='ace':return v['scores'][0][1]>=SURE
    return sum(a[2]>=25 for a in v['after'][1:])==1      # one long flight after the serve is a bad pass; more means play went on
def action(game,k,v):
    """kill, block or ace, or None to show nothing. Clips already looked at by eye (checked.json) use that answer."""
    if not keep(v):return None
    if v['action']=='ace':return 'ace'
    c=CHECKED.get(game,{}).get(k)
    if c and abs(c[0]-v['at'])<.5:return dict(K='kill',B='block').get(c[1])
    if 'net' not in v:return None
    o=sorted(range(3),key=lambda i:-v['net'][i]);return ('kill','block',None)[o[0]] if v['net'][o[0]]-v['net'][o[1]]>=CLEAR else None
if __name__=='__main__':
    S=Path(sys.argv[1]);tot=Counter()
    for f in sorted((Path(__file__).parent/'out').glob('Game*.json')):
        C=json.loads(f.read_text())['clips'];st=json.loads((S/f.stem/'state.json').read_text(encoding='utf-8'));K={r['id']:r for r in st['rallies']}
        out={k:dict(action=a,players=[s[0] for s in v['scores'][:2]]) for k,v in C.items() if k in K and (a:=action(f.stem,k,v))}
        n=Counter(v['action'] for v in out.values());tot+=n;todo=sum(K[k]['status']=='todo' for k in out)
        print(f"{f.stem}: {len(out)} of {len(C)} clips scanned get a suggestion {dict(n)}, {todo} still to do, {sum(K[k]['kind']=='auto' for k in out)} sure rallies, {sum('error' in (v or {}) for v in C.values())} errors")
        if '--write' in sys.argv:
            t=S/f.stem/'suggest.tmp';t.write_text(json.dumps(out),encoding='utf-8');t.replace(S/f.stem/'suggest.json')
    print(dict(tot),sum(tot.values()))
