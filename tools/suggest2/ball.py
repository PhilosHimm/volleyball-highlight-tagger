import json,csv,numpy as np
from pathlib import Path
B=Path(__file__).resolve().parents[2]
def track(name):
    a=np.genfromtxt(B/'sessions'/name/'ball.csv',delimiter=',',skip_header=1);return a   # frame, seen, x, y, radius
def state(name):
    """The saved clips, with start and end of the full rally rather than of the highlight cut from it."""
    s=json.loads((B/'sessions'/name/'state.json').read_text(encoding='utf-8'))
    for r in s['rallies']:
        if r.get('full'):r['start'],r['end']=r['full']
    return s
def names():return {p['id']:p['name'] for p in json.load(open(B/'players.json',encoding='utf-8'))}
