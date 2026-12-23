"""Offline classroom viewer. Bake bounded, independently sampled geometry."""
from pathlib import Path
import json
from .models import BUILD,PALETTE
from .camera import pose
from .bridge import validate

def export(s,path):
    validate(s)
    count=min(181,s['frames'],max(2,12000//len(list(BUILD[s['kind']](s,0)))))
    frames=[]
    for j in range(count):
        t=j/max(1,count-1)
        frames.append([list(BUILD[s['kind']](s,t)),pose(s,t)])
    payload=json.dumps([s,frames,PALETTE],ensure_ascii=True).replace('<',r'\u003c')
    template=Path(__file__).with_name('lab.html').read_text(encoding='utf8')
    with path.open('x',encoding='utf8') as f:
        f.write(template.replace('__DATA__',payload))
    return {'samples':count,'viewer':str(path)}
