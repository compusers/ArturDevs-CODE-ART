"""Geometry in metres, XYZ Euler angles in radians, RGB in linear space."""
from math import pi, sin, cos, atan2, hypot

PALETTE = dict(ink=(.025,.055,.08), steel=(.32,.45,.53), ivory=(.91,.87,.75),
               oak=(.63,.35,.14), copper=(.88,.34,.075), teal=(.018,.43,.39),
               mint=(.32,.72,.63), gold=(1,.62,.035), blue=(.04,.42,1), red=(.82,.06,.025))

def part(name, xyz, size, color, shape='box', rotation=(0,0,0)):
    return dict(name=name,xyz=xyz,size=size,color=color,shape=shape,rotation=rotation)

def model(s,t):
    r = s.get('radius',.65)
    yield part('base',(0,0,.1),(3,2,.2),'ink')
    yield part('shaft',(0,0,1.3),(.55,.55,2.35),'steel','cylinder')
    for i in range(3):
        lift=.45*(i+1)*sin(pi*t)**2 if s.get("explode") else 0
        if s.get("cutaway") and i==1: continue
        yield part('ring'+str(i),(0,0,.58+.65*i+lift),(2*r,2*r,.45),'copper','cylinder')
    for x in (-1.2,1.2):
        for y in (-.75,.75):
            yield part(f'bolt{x}{y}',(x,y,.24),(.19,.19,.08),'steel','bolt')

BUILD = {'model':model}
