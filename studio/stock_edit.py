"""Deterministic tag matching and measured cut candidates. No invented semantic or beat confidence."""
import math,re,unicodedata
from pathlib import Path
from studio.contract import fields,number,frames,source,sha256,resolve,FPS
from studio.stock_policy import catalog,grant,orientation,VIDEO_EXTENSIONS,DEFAULT
from studio.media import probe,stream,duration,preflight

def tokens(text):
    return set(re.findall(r"\w+", "".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))))

def clock(brief,master):
    fields(brief,("schema","formats","duration","scenes","snap_seconds","transition"),("schema","formats","duration","scenes"))
    if brief["schema"]!=1 or not isinstance(brief["formats"],list) or not brief["formats"] or len(set(brief["formats"]))!=len(brief["formats"]) or any(x not in ("horizontal","vertical","square") for x in brief["formats"]):raise ValueError("invalid stock brief")
    n=frames(number(brief["duration"],.5,600));scenes=brief["scenes"]
    if not isinstance(scenes,list) or not 1<=len(scenes)<=80:raise ValueError("invalid scene list")
    snap=frames(number(brief.get("snap_seconds",0),0,.25));transition=frames(number(brief.get("transition",0),0,.5))
    boundaries=[0];queries=[]
    for scene in scenes:
        fields(scene,("end","query"),("end","query"))
        end=frames(number(scene["end"],0,n/FPS+.02))
        if end-boundaries[-1]<max(12,2*transition+1) or end>n:raise ValueError("scene durations too short or unordered")
        q=scene["query"]
        if not isinstance(q,str) or not tokens(q) or len(q)>150:raise ValueError("invalid scene query")
        queries.append(q);boundaries.append(end)
    if boundaries[-1]!=n:raise ValueError("scenes do not cover the full clock")
    observed=[]
    if master:
        if abs(duration(probe(master),"audio")-n/FPS)>.06:raise ValueError("audio master does not match brief duration")
        if snap:
            from studio.analysis import rhythm
            observed=sorted({frames(t) for t in rhythm(master)["onset_candidates"]})
    elif snap:raise ValueError("onset snapping requires a local audio master")
    original=boundaries[:]
    for i in range(1,len(boundaries)-1):
        minimum=max(12,2*transition+1)
        choices=[t for t in observed if abs(t-original[i])<=snap and boundaries[i-1]+minimum<=t<=original[i+1]-minimum]
        if choices:boundaries[i]=min(choices,key=lambda t:(abs(t-original[i]),t))
    return boundaries,original,queries,transition,observed

def candidates(assets,cat):
    result=[]
    for name,row in catalog(cat).items():
        m=row["metadata"];commercial,_=grant(m)
        if not commercial:continue
        p=source(assets,name,VIDEO_EXTENSIONS)
        if sha256(p)!=row["sha256"] or p.stat().st_size!=row["bytes"]:raise ValueError("catalogued bytes changed")
        meta=probe(p);v=stream(meta,"video")
        if not v:raise ValueError("catalogued asset has no video")
        result.append((name,p,orientation(v),math.floor(duration(meta,"video")*FPS+1e-5),tokens(" ".join(m["tags"]))))
    return result

def suggest(brief,assets,catalogue,master_name=None,detect_scenes=True):
    assets=Path(assets).resolve();cat=source(assets,catalogue,(".json",))
    master=source(assets,master_name,(".mp3",".wav",".m4a",".aac",".flac",".ogg")) if master_name else None
    boundaries,requested,queries,transition,observed=clock(brief,master)
    pool=candidates(assets,cat);cuts_cache={};plans={};analyzed=0
    for fmt in brief["formats"]:
        clips=[];used=set();unresolved=[]
        for i,q in enumerate(queries):
            need=boundaries[i+1]-boundaries[i]+(transition if i+1<len(queries) else 0)
            qt=tokens(q)
            ranked=sorted(((-len(qt&t),name,path,total) for name,path,o,total,t in pool if o==fmt and total>=need and qt&t and name not in used))
            selected=None
            for score,name,path,total in ranked[:8]:
                if name not in cuts_cache:
                    if detect_scenes and (analyzed>=20 or total>600*FPS):continue
                    cuts_cache[name]=[0,total]
                    if detect_scenes:
                        from studio.analysis import diagnostics
                        analyzed+=1
                        cuts_cache[name]=sorted(set([0,total]+[frames(x) for x in diagnostics(path).get("scene_candidates",[]) if 0<frames(x)<total]))
                spans=[(b-a,a) for a,b in zip(cuts_cache[name],cuts_cache[name][1:]) if b-a>=need]
                if not spans:continue
                length,start=max(spans,key=lambda x:(x[0],-x[1]));start+=(length-need)//2
                selected={"file":name,"in":start/FPS,"out":(start+need)/FPS,"speed":1,"transition":transition/FPS if i else 0,"transition_kind":"fade"}
                used.add(name);break
            if selected:clips.append(selected)
            else:unresolved.append({"scene":i,"query":q,"start_frame":boundaries[i],"end_frame":boundaries[i+1]})
        plans[fmt]={"clips":clips,"unresolved":unresolved}
    return {"schema":1,"review_required":True,"catalogue":catalogue,"catalogue_sha256":sha256(cat),"master":master_name,"master_sha256":sha256(master) if master else None,"requested_boundaries":requested,"boundaries":boundaries,"measured_onset_frames":observed,"selection_method":"lexical tags + duration + native orientation; candidate scene boundaries; no semantic certification","plans":plans}

def approve(draft,fmt,assets,confirmed):
    if not confirmed or draft.get("schema")!=1 or draft.get("review_required") is not True:raise ValueError("explicit review required")
    cat=source(assets,draft["catalogue"],(".json",))
    if sha256(cat)!=draft["catalogue_sha256"]:raise ValueError("catalogue has changed")
    selected=draft["plans"][fmt]
    if selected["unresolved"]:raise ValueError("unresolved scenes cannot be rendered")
    master=draft.get("master")
    if master and sha256(source(assets,master,(".mp3",".wav",".m4a",".aac",".flac",".ogg")))!=draft["master_sha256"]:raise ValueError("master has changed")
    edl={"schema":1,"profile":"music" if master else "commercial","formats":[fmt],"quality":"full-hd","clips":selected["clips"],"audio":{"mode":"master","file":master} if master else {"mode":"silent"},"caption_mode":"off","watermark":False,"covers":False,"media_policy":{**DEFAULT,"catalog":draft["catalogue"]}}
    plan=resolve(edl,assets);preflight(plan,assets)
    if plan["frames"]!=draft["boundaries"][-1]:raise ValueError("approved EDL clock mismatch")
    return edl
