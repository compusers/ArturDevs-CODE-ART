"""Rectangular room schedule and explicit wall segments, in metres."""
from math import hypot,atan2
from .camera import smooth
from .models import part

def scalar(x,low,high):
    if type(x) not in (int,float) or not low<=x<=high:
        raise ValueError('measurement outside plan')

def check(s):
    for key in ('width','depth'):
        scalar(s.get(key),2,60)
    scalar(s.get('height',2.7),2,6)
    w,d=s['width'],s['depth']
    for key,limit in [('walls',180),('rooms',60)]:
        if not isinstance(s.get(key),list) or not 1<=len(s[key])<=limit:
            raise ValueError(key)
    seen=[]
    for row in s['rooms']:
        if not isinstance(row,list) or len(row)!=5:
            raise ValueError('room')
        label,x,y,a,b=row
        if not isinstance(label,str) or not 1<=len(label.strip())<=36 or not label.isprintable():
            raise ValueError('label')
        scalar(x,0,w); scalar(y,0,d)
        scalar(a,.2,w-x+1e-8); scalar(b,.2,d-y+1e-8)
        if any(min(x+a,X+A)-max(x,X)>1e-8 and min(y+b,Y+B)-max(y,Y)>1e-8 for X,Y,A,B in seen):
            raise ValueError('rooms overlap')
        seen.append((x,y,a,b))
    for wall in s['walls']:
        if not isinstance(wall,list) or len(wall)!=4:
            raise ValueError('wall')
        x,y,X,Y=wall
        for v,limit in zip(wall,[w,d,w,d]):
            scalar(v,0,limit)
        if hypot(X-x,Y-y)<.1:
            raise ValueError('short wall')

def plan(s,t):
    w,d=s['width'],s['depth']
    yield part('slab',(0,0,-.15),(w+.48,d+.48,.28),'ink')
    for i,(_,x,y,a,b) in enumerate(s['rooms']):
        yield part('room'+str(i),(x+(a-w)/2,y+(b-d)/2,.025),(a-.02,b-.02,.07),
                   ('oak','mint','ivory','steel','teal')[i%5])
    h=.11+(s.get('height',2.7)-.11)*smooth((t-.16)/.52)
    for i,(x,y,X,Y) in enumerate(s['walls']):
        yield part('wall'+str(i),((x+X-w)/2,(y+Y-d)/2,h/2+.06),
                   (hypot(X-x,Y-y)+.04,.14,h),'ivory','box',(0,0,atan2(Y-y,X-x)))
