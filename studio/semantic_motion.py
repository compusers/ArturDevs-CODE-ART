"""Frame-clocked motion graphics for Studio: explicit cues, no inferred word times."""
import math
from studio.contract import FPS,fields,number,string
from studio.captions import ass_stamp

def resolve_events(items,cues,total):
    if not isinstance(items,list) or len(items)>100:
        raise ValueError("invalid semantic events")
    events=[]
    for item in items:
        fields(item,("id","start","anchor","duration","kind","text","target","unit","placement","animation"),("id","duration","kind","text"))
        if ("start" in item)==("anchor" in item):
            raise ValueError("semantic event needs exactly one start or word anchor")
        if "anchor" in item:
            a=fields(item["anchor"],("cue","word"),("cue","word"))
            i,j=a["cue"],a["word"]
            if type(i)!=int or type(j)!=int or not 0<=i<len(cues) or not 0<=j<len(cues[i].get("words",[])):
                raise ValueError("word anchor needs actual timed cue")
            word=cues[i]["words"][j]
            if "end" not in word:
                raise ValueError("word anchor needs explicit start and end")
            t=word["time"]
        else:
            t=number(item["start"],0,total/FPS)
        start=math.ceil(t*FPS-1e-8)
        length=round(number(item["duration"],.3,15)*FPS)
        kind=item["kind"]; placement=item.get("placement","top"); animation=item.get("animation","fade")
        if start+length>total or kind not in ("title","callout","metric") or placement not in ("top","center") or animation not in ("fade","slide","pop"):
            raise ValueError("invalid semantic event interval or style")
        event={"id":string(item["id"],40),"start_frame":start,"frames":length,"kind":kind,
               "text":string(item["text"],80),"placement":placement,"animation":animation}
        if kind=="metric":
            if type(item.get("target"))!=int:raise ValueError("metric target must be integer")
            event["target"]=int(number(item["target"],-999999,999999))
            event["unit"]=string(item["unit"],12) if "unit" in item else ""
        elif "target" in item or "unit" in item:
            raise ValueError("only metric events use target/unit")
        if any(e["id"]==event["id"] or (e["placement"]==placement and start<e["start_frame"]+e["frames"] and e["start_frame"]<start+length) for e in events):
            raise ValueError("duplicate event or overlapping semantic placement")
        events.append(event)
    return sorted(events,key=lambda e:e["start_frame"])

def clean(text):
    return text.replace("\\","／").replace("{","｛").replace("}","｝").replace("\n"," ").replace("\r"," ").replace("\t"," ")

def title_motion(events,size):
    w,h=size
    base=max(12,round(min(w,h)*.067))
    header=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Motion,DejaVu Sans,{base},&H00FFFFFF,&H00FFFFFF,&H00211A13,&H80211A13,-1,0,0,0,100,100,0,0,3,4,0,5,20,20,20,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def line(a,b,tags,text):
        return f"Dialogue: 0,{ass_stamp(a/FPS)},{ass_stamp(b/FPS)},Motion,,0,0,0,,{{{tags}}}{clean(text)}\n"
    for e in events:
        start,length=e["start_frame"],e["frames"]
        x,y=w//2,round(h*(.20 if e["placement"]=="top" else .5))
        maxlen=len(e["text"])+(15 if e["kind"]=="metric" else 0)
        font=min(base,max(10,int(w*.85/(maxlen*.62))))
        pos=f"\\fs{font}\\pos({x},{y})"
        if e["kind"]=="metric":
            # Use actual authored target, animate counter on the same global clock.
            step=max(1,round(FPS/5)); stops=list(range(0,length,step))
            for i,offset in enumerate(stops):
                end=stops[i+1] if i+1<len(stops) else length
                progress=1 if i==len(stops)-1 else min(1,offset/max(1,length*.65))
                value=round(e["target"]*progress)
                header+=line(start+offset,start+end,pos,f"{e['text']} · {value}{e['unit']}")
        else:
            transition=min(350,round(length/FPS*1000/3))
            style=pos+f"\\fad({transition},{transition})"
            if e["animation"]=="slide":
                style=f"\\fs{font}\\move({x},{y+round(h*.07)},{x},{y},0,{transition})\\fad({transition},{transition})"
            elif e["animation"]=="pop":
                style+=f"\\fscx70\\fscy70\\t(0,{transition},\\fscx100\\fscy100)"
            header+=line(start,start+length,style,e["text"])
    return header

def overlay_position(o,axis):
    origin=o[axis]
    if "motion" not in o:return str(origin)
    target=o["motion"][axis]
    p=f"clip((t-{o['start']})/({o['end']-o['start']}),0,1)"
    if o["motion"].get("ease","linear")=="smooth":
        p=f"({p})*({p})*(3-2*({p}))"
    return f"({origin}+({target-origin})*({p}))"
