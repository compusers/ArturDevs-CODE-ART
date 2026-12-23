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

def crank(s,t):
    a=2*pi*t
    x,z=.46*cos(a),1+.46*sin(a)
    end=x+(1.25**2-(z-1)**2)**.5
    yield part('wheel',(-.8,0,1),(1.3,1.3,.22),'steel','cylinder',(pi/2,0,0))
    yield part('pin',(x-.8,-.2,z),(.18,.18,.25),'gold','cylinder',(pi/2,0,0))
    yield part('rod',((x+end)/2-.8,-.32,(1+z)/2),(1.25,.11,.13),'copper','box',(0,atan2(z-1,end-x),0))
    yield part('piston',(end-.8,-.22,1),(.35,.36,.52),'teal')
    yield part('rail',(.6,-.22,.68),(1.8,.4,.10),'steel')

def architecture(s,t):
    from .architecture import plan
    return plan(s,t)

BUILD.update(architecture=architecture,crank=crank)

def flow(s,t):
    # Cylinders along an XZ polyline. The coloured pulse travels by arc length.
    points=[(-1.4,.3),(-1.4,1.7),(1.4,1.7),(1.4,.3),(-1.4,.3)]
    color={'eléctrico':'gold','hidráulico':'blue','datos':'mint'}[s.get('medium','eléctrico')]
    distance=t*8.4
    yield part('panel',(0,.25,1),(3.4,.35,2.1),'ink')
    for i,((x,z),(X,Z)) in enumerate(zip(points,points[1:])):
        length=hypot(X-x,Z-z)
        yield part('cable'+str(i),((x+X)/2,0,(z+Z)/2),(.1,.1,length),
                   'copper' if i<2 else 'steel','cylinder',(0,atan2(X-x,Z-z),0))
        if 0<=distance<length or (i==3 and distance>=0):
            u=min(1,distance/length)
            yield part('pulse',(x+u*(X-x),-.1,z+u*(Z-z)),(.29,.29,.18),color,'cylinder',(pi/2,0,0))
            distance=-10
        elif distance>=0:
            distance-=length

BUILD['flow']=flow

def pendulum(s,t):
    from .physics import balance
    return balance(s,t)

BUILD['balance']=pendulum
