"""Single pivot driven inverted pendulum. SI, 120 Hz semi-implicit Euler."""
from functools import lru_cache
from math import sin,cos,radians,degrees
from .models import part

@lru_cache(maxsize=8)
def trajectory(frames,angle,damping,gain):
    a,v=radians(angle),0.
    result=[]
    for i in range(frames):
        result.append((a,v))
        for _ in range(4):
            v+=(9.81*sin(a)-gain*a-damping*v)/120
            a+=v/120
            if abs(a)>radians(65):
                a=max(-radians(65),min(radians(65),a))
                v=0.
    return result

def state(s,t):
    n=s['frames']
    return trajectory(n,s.get('angle',24),s.get('damping',3),s.get('gain',24))[round(t*(n-1))]

def balance(s,t):
    a,v=state(s,t)
    yield part('stand',(0,0,.12),(3,1,.2),'steel')
    yield part('pivot',(0,0,.48),(.52,.52,.48),'copper','cylinder',(1.570796,0,0))
    yield part('lever',(.5*sin(a),0,.48+.5*cos(a)),(.13,.14,1),'ivory','box',(0,a,0))
    yield part('mass',(sin(a),0,.48+cos(a)),(.55,.52,.45),'teal','box',(0,a,0))

def samples(s):
    return [{'frame':i,'seconds':i/30,'deg':round(degrees(a),4),'deg_s':round(degrees(v),4)}
            for i,(a,v) in enumerate(trajectory(s['frames'],s.get('angle',24),s.get('damping',3),s.get('gain',24)))]
