"""Deterministic cartographic animation with flat, explicitly stylized projection."""
import math
from PIL import Image,ImageDraw,ImageFont

COLORS={"background":"#101d2d","land":"#34515a","water":"#172f47","building":"#667d83","road":"#91a7ad","route":"#fcbd5d","poi":"#f7e6ce"}

def camera_at(keys,frame):
    for a,b in zip(keys,keys[1:]):
        if frame<=b["frame"]:
            t=max(0,min(1,(frame-a["frame"])/(b["frame"]-a["frame"])));t=t*t*(3-2*t)
            return {"center":[x+(y-x)*t for x,y in zip(a["center"],b["center"])],"span":math.exp(math.log(a["span"])*(1-t)+math.log(b["span"])*t),"pitch":a.get("pitch",0)+(b.get("pitch",0)-a.get("pitch",0))*t,"heading":a.get("heading",0)+((b.get("heading",0)-a.get("heading",0)+180)%360-180)*t}
    return keys[-1]

def projector(camera,size):
    w,h=size;lon,lat=camera["center"];scale=w/camera["span"];cos=max(.087,math.cos(math.radians(lat)))
    def project(p):return (w/2+(p[0]-lon)*scale*cos,h/2-(p[1]-lat)*scale)
    return project

def route_prefix(points,f):
    if f<=0:return points[:1]
    lengths=[math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:])]
    remaining=sum(lengths)*min(f,1);out=[points[0]]
    for a,b,n in zip(points,points[1:],lengths):
        if n==0:continue
        if remaining<n:
            q=remaining/n;out.append((a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q));break
        out.append(b);remaining-=n
    return out

def font(size):
    try:return ImageFont.truetype("DejaVuSans.ttf",size)
    except OSError:return ImageFont.load_default()

def overlay(image,title,credit):
    d=ImageDraw.Draw(image);w,h=image.size;f=font(max(12,round(min(w,h)*.044)));small=font(max(11,round(min(w,h)*.029)))
    margin=max(10,round(min(w,h)*.035))
    if title:
        # Keep title legible regardless of map detail.
        text=title
        while d.textlength(text,font=f)>w-2*margin and len(text)>1:text=text[:-1]
        d.rounded_rectangle((margin,margin,margin+d.textlength(text,font=f)+20,margin+getattr(f,"size",12)+16),radius=8,fill="#101d2d")
        d.text((margin+10,margin+6),text,font=f,fill="white")
    if credit:
        words=credit.split();lines=[];current=""
        for word in words:
            tentative=(current+" "+word).strip()
            if current and d.textlength(tentative,font=small)>w-2*margin-20:lines.append(current);current=word
            else:current=tentative
        if current:lines.append(current)
        # Wrap even long URLs without silently truncating attribution.
        wrapped=[]
        for line in lines:
            while d.textlength(line,font=small)>w-2*margin-20:
                cut=len(line)-1
                while cut>1 and d.textlength(line[:cut],font=small)>w-2*margin-20:cut-=1
                wrapped.append(line[:cut]);line=line[cut:]
            wrapped.append(line)
        line_h=max(14,round(getattr(small,"size",11)*1.35));top=h-margin-line_h*len(wrapped)-12
        d.rectangle((margin,top,w-margin,h-margin),fill="#101d2d")
        for i,line in enumerate(wrapped):d.text((margin+10,top+6+i*line_h),line,font=small,fill="white")
    return image

def paint(plan,size,frame):
    if plan["mode"]=="3d":
        from studio.geo_perspective import paint_perspective
        return paint_perspective(plan,size,frame)
    im=Image.new("RGB",size,COLORS["background"]);d=ImageDraw.Draw(im);w,h=size
    cam=camera_at(plan["camera"],frame);project=projector(cam,size)
    unit=max(2,round(min(w,h)*.006))
    for role in ("land","water","building","road","route","poi"):
        for feature in plan["features"]:
            if feature["role"]!=role:continue
            kind=feature["kind"];c=feature["coords"]
            if kind=="polygon":
                rings=[[project(p) for p in ring] for ring in c]
                d.polygon(rings[0],fill=COLORS[role],outline="#54727a")
                for ring in rings[1:]:d.polygon(ring,fill=COLORS["background"])
            elif kind=="line":
                pts=[project(p) for p in c]
                if role=="route" and plan["route_progress"]:pts=route_prefix(pts,frame/max(1,plan["frames"]-1))
                if len(pts)>1:d.line(pts,fill=COLORS[role],width=unit*(2 if role=="route" else 1),joint="curve")
            else:
                x,y=project(c)
                if not -10<=x<=w+10 or not -10<=y<=h+10:continue
                d.ellipse((x-unit*2,y-unit*2,x+unit*2,y+unit*2),fill=COLORS["poi"],outline="#101d2d",width=unit)
                if feature["name"]:d.text((x+unit*3,y-unit*2),feature["name"],font=font(max(12,round(min(w,h)*.035))),fill="white",stroke_width=1,stroke_fill="#101d2d")
    return overlay(im,plan["title"],plan["metadata"]["credit"])
