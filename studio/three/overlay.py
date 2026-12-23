"""Screen space annotations from Blender's projected component centres."""
from PIL import Image,ImageDraw,ImageFont
from math import atan2,sin,cos

def annotate(src,dest,s,points,t):
    with Image.open(src) as raw:
        img=raw.convert('RGB')
    w,h=img.size
    k=min(w,h)/360
    d=ImageDraw.Draw(img)
    def tag(x,y,label,accent='#ffffff',size=12):
        font=ImageFont.truetype('DejaVuSans-Bold.ttf',round(k*size))
        while d.textlength(label,font=font)>w*.88 and font.size>8:
            font=font.font_variant(size=font.size-1)
        r=d.textlength(label,font=font)/2+8*k
        x=max(r,min(w-r,x));y=max(13*k,min(h-13*k,y))
        d.rounded_rectangle((x-r,y-12*k,x+r,y+12*k),6*k,fill='#0c2131')
        d.text((x,y),label,anchor='mm',font=font,fill=accent)
    if s['kind']=='architecture':
        area=sum(a*b for _,x,y,a,b in s['rooms'])
        tag(w/2,23*k,f'PLANTA   /   {area:g} m²    ·    {s["width"]:g} × {s["depth"]:g} m','#99ecda')
        if t < .35:
            for j,(name,x,y,a,b) in enumerate(s['rooms']):
                X,Y=points['room'+str(j)]
                tag(X,Y,f'{j+1}',size=10)
            tag(w/2,h-23*k,'Distribución    ·    Vista superior')
        else:
            j=min(len(s['rooms'])-1,int((t-.35)/.65*len(s['rooms'])))
            name,x,y,a,b=s['rooms'][j]
            X,Y=points['room'+str(j)]
            d.line((X,Y,w/2,h-23*k),fill='#ffdf83',width=max(1,round(k*1.6)))
            d.ellipse((X-5*k,Y-5*k,X+5*k,Y+5*k),fill='#ffdf83',outline='white')
            tag(w/2,h-23*k,f'{j+1:02}    /    {name}    ·    {a*b:g} m²','#ffdf83')
    elif 'mark' in s:
        X,Y=points[s['mark']]
        x=w*.5;y=h*.15
        a=atan2(Y-y,X-x)
        d.line((x,y,X,Y),fill='#ffcc5c',width=round(k*2))
        for delta in (-.45,.45):
            d.line((X,Y,X-12*k*cos(a+delta),Y-12*k*sin(a+delta)),fill='#ffcc5c',width=round(k*2))
        tag(x,y,s.get('label',s['mark']))
    if s['kind']=='flow':
        tag(w/2,26*k,('Ida' if t<.5 else 'Retorno')+'    ·    '+s.get('medium','eléctrico'))
    if s["kind"]=="balance":
        from .physics import state,degrees
        a,v=state(s,t)
        tag(w/2,h-47*k,f"{degrees(a):+.1f}°     |     {degrees(v):+.1f}°/s".replace(".",","),"#7ff1ca")
        count=round((s["frames"]-1)*t)
        history=[(w/2+(j-count+45)*2*k,h-19*k-degrees(state(s,j/max(1,s["frames"]-1))[0])*k*.22) for j in range(max(0,count-90),count+1)]
        if count: d.line(history,fill="#7ff1ca",width=round(k*2))
    img.save(dest)
