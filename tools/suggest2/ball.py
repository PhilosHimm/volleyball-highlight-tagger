import json,csv,numpy as np
from pathlib import Path
B=Path('D:/volleyball')
def track(name):
    a=np.genfromtxt(B/'sessions'/name/'ball.csv',delimiter=',',skip_header=1);return a   # frame, seen, x, y, radius
def state(name):return json.loads((B/'sessions'/name/'state.json').read_text(encoding='utf-8'))
def names():return {p['id']:p['name'] for p in json.load(open(B/'players.json',encoding='utf-8'))}
