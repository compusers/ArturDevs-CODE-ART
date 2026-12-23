from math import hypot,sin,cos,pi

def smooth(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)

def size(s):
    a,b={'draft':(640,360),'hd':(1280,720),'full':(1920,1080)}[s.get('quality','draft')]
    return {'horizontal':(a,b),'vertical':(b,a),'square':(b,b)}[s.get('format','horizontal')]

def pose(s,t):
    mode=s.get('camera','orbit')
    u=smooth(t)
    angle={'orbit':2*pi*u,'detail':.8*u,'front':0,'plan':0,'follow':.3,'reveal':.82*smooth((t-.15)/.85)}[mode]
    pitch=1.57079 if mode=='plan' else .42
    span=4.5
    if s.get("explode"): span=6
    target=(0,0,1.1)
    if mode=='detail':
        span*=1-.58*sin(pi*u)
    if s.get('kind')=='architecture':
        if mode=='reveal': pitch=1.57079-.62*smooth((t-.15)/.72)
        span=hypot(s["width"],s["depth"])+.6*s.get("height",2.7)+.6
        target=(0,0,s.get('height',2.7)*.4)
    if mode=='follow' and s.get('kind')=='balance':
        from .physics import state
        a,_=state(s,t)
        target=(sin(a),0,.48+cos(a))
        span=3.5
    w,h=size(s)
    return target,(sin(angle)*cos(pitch),-cos(angle)*cos(pitch),sin(pitch)),span*max(w/h,h/w)
