"""Studio's immutable, versioned edit-decision contract."""
import hashlib
import json
import math
from pathlib import Path

VERSION = "0.12.0-alpha.1"
FORMATS = {"horizontal": (1920, 1080), "vertical": (1080, 1920), "square": (1080, 1080)}
PROFILES = ("music", "academy", "commercial", "documentary", "real-estate", "social")
COLORS = ("natural", "teal-orange", "golden", "noir", "vintage", "cyberpunk", "dark", "cold", "dreamy")
FPS = 30
MAX_SECONDS = 600
MAX_CLIPS = 80


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fields(obj, allowed, required=()):
    if not isinstance(obj, dict) or set(obj) - set(allowed) or set(required) - set(obj):
        raise ValueError("unknown or missing fields")
    return obj


def number(v, low, high):
    if type(v) not in (int, float) or not math.isfinite(v) or not low <= v <= high:
        raise ValueError(f"number outside [{low}, {high}]")
    return float(v)


def boolean(v):
    if type(v) is not bool:
        raise ValueError("boolean required")
    return v


def string(v, maxlen=500):
    if not isinstance(v, str) or not v.strip() or len(v) > maxlen or any(ord(c)<32 and c not in "\n\t" for c in v):
        raise ValueError("invalid text")
    return v


def source(root, relative, extensions):
    root = Path(root).resolve()
    string(relative, 250)
    p = (root / relative).resolve()
    if Path(relative).is_absolute() or not p.is_relative_to(root) or p.suffix.lower() not in extensions or not p.is_file():
        raise ValueError("asset must be a supported file inside the project")
    if p.stat().st_size > 4 * 1024**3:
        raise ValueError("asset exceeds 4 GiB")
    return p


def frames(v):
    return round(v * FPS)


def cues(items, end):
    if not isinstance(items, list) or len(items) > 3000:
        raise ValueError("invalid captions")
    result = []
    prev = 0
    for item in items:
        fields(item, ("start", "end", "text","words"), ("start", "end", "text"))
        a, b = number(item["start"], 0, end), number(item["end"], 0, end)
        if a < prev or b <= a:
            raise ValueError("captions must be ordered, nonoverlapping and nonempty")
        cue={"start": a, "end": b, "text": string(item["text"], 250)}
        if "words" in item:
            words=item["words"]
            if not isinstance(words,list) or not 1<=len(words)<=40: raise ValueError("invalid word cues")
            times=[]; prev_word=a-.01; previous_end=a
            for word in words:
                fields(word,("time","end","text"),("time","text"))
                t=number(word["time"],a,b)
                if t<=prev_word or t>=b or t<previous_end: raise ValueError("word times out of order")
                timed={"time":t,"text":string(word["text"],40)}
                if "end" in word:
                    e=number(word["end"],t,b)
                    if e-t<.01-1e-9:raise ValueError("word end must follow the start")
                    timed["end"]=e
                    previous_end=e
                else:previous_end=t
                times.append(timed)
                prev_word=t
            if abs(times[0]["time"]-a)>.005 or " ".join(w["text"] for w in times).split()!=cue["text"].split():
                raise ValueError("word cues must match phrase and start")
            cue["words"]=times
        result.append(cue)
        prev = b
    return result


def clip(item, root):
    fields(item, ("file","in","out","speed","color","intensity","focus","transition","vignette","stabilize","gain","fade","adjust","transition_kind","blur","lut","overlays"), ("file","in","out"))
    path = source(root, item["file"], (".mp4",".mov",".mkv",".webm",".m4v"))
    a, b = number(item["in"], 0, 7200), number(item["out"], 0, 7200)
    speed = number(item.get("speed",1), .5, 2)
    n = frames((b-a)/speed)
    if n < 3 or n > FPS*MAX_SECONDS:
        raise ValueError("invalid clip duration")
    color = item.get("color","natural")
    if color not in COLORS:
        raise ValueError("unknown color")
    focus = item.get("focus",{})
    fields(focus, FORMATS)
    for point in focus.values():
        if not isinstance(point,list) or len(point)!=2:
            raise ValueError("focus requires x/y")
        for v in point: number(v,0,1)
    adjust = item.get("adjust", {})
    fields(adjust, ("brightness","contrast","saturation","gamma"))
    adjust = {"brightness":number(adjust.get("brightness",0),-.2,.2),
              "contrast":number(adjust.get("contrast",1),.5,1.5),
              "saturation":number(adjust.get("saturation",1),0,2),
              "gamma":number(adjust.get("gamma",1),.5,2)}
    kind=item.get("transition_kind","fade")
    if kind not in ("fade","wipeleft","wiperight","slideleft","dissolve"):
        raise ValueError("invalid transition type")
    blur=item.get("blur",{})
    fields(blur,FORMATS)
    for region in blur.values():
        keyframed=isinstance(region,dict)
        if keyframed:
            fields(region,("from","to","ease"),("from","to"))
            if region.get("ease","linear") not in ("linear","smooth"):raise ValueError("invalid blur easing")
            values=region["from"]
        else:values=region
        if not isinstance(values,list) or len(values)!=4:
            raise ValueError("blur needs x,y,width,height")
        x,y,w,h=[number(v,0,1) for v in values]
        if w<.05 or h<.05 or x+w>1 or y+h>1: raise ValueError("invalid blur region")
        if keyframed:
            dest=region["to"]
            if not isinstance(dest,list) or len(dest)!=2:raise ValueError("blur destination needs x,y")
            dx,dy=[number(v,0,1) for v in dest]
            if dx+w>1 or dy+h>1:raise ValueError("blur destination outside frame")
    lut=item.get("lut")
    if lut is not None:
        p=source(root,lut,(".cube",))
        if p.stat().st_size>20*1024*1024: raise ValueError("LUT too large")
    overlays=item.get("overlays",[])
    if not isinstance(overlays,list) or len(overlays)>4: raise ValueError("invalid overlays")
    for o in overlays:
        fields(o,("file","start","end","width","x","y","motion"),("file","start","end","width","x","y"))
        p=source(root,o["file"],(".png",))
        if p.stat().st_size>40*1024*1024: raise ValueError("overlay too large")
        if number(o["end"],0,n/FPS)<=number(o["start"],0,n/FPS): raise ValueError("overlay interval")
        for field in ("x","y"): number(o[field],0,1)
        number(o["width"],.05,1)
        if "motion" in o:
            m=fields(o["motion"],("x","y","ease"),("x","y"))
            number(m["x"],0,1);number(m["y"],0,1)
            if m.get("ease","linear") not in ("linear","smooth"):raise ValueError("invalid overlay easing")
    return {"lut":lut,"overlays":overlays,"adjust":adjust,"transition_kind":kind,"blur":blur,"file":str(path.relative_to(Path(root).resolve())),"in":a,"out":b,"speed":speed,"frames":n,
            "color":color,"intensity":number(item.get("intensity",1),0,1),"focus":focus,
            "transition":frames(number(item.get("transition",0),0,2)),
            "vignette":boolean(item.get("vignette",False)),"stabilize":boolean(item.get("stabilize",False)),
            "gain":number(item.get("gain",1),0,2),"fade":frames(number(item.get("fade",0),0,2))}


def resolve(obj, root):
    fields(obj, ("schema","profile","formats","quality","clips","audio","captions","caption_mode","lyrics_alignment","watermark","watermark_style","segment_seconds","covers","academy","music_revision","scene_events","media_policy"), ("schema","profile","clips"))
    if obj["schema"] != 1 or type(obj["schema"]) is not int or obj["profile"] not in PROFILES:
        raise ValueError("unsupported schema/profile")
    if not isinstance(obj["clips"],list) or not 1 <= len(obj["clips"]) <= MAX_CLIPS:
        raise ValueError("invalid clip count")
    clips = [clip(x,root) for x in obj["clips"]]
    total = 0
    for i,c in enumerate(clips):
        t = c["transition"]
        if (i==0 and t) or (i and t >= min(c["frames"], clips[i-1]["frames"])) or 2*c["fade"] >= c["frames"]:
            raise ValueError("transition/fade exceeds clip")
        if i and t + clips[i-1]["transition"] >= clips[i-1]["frames"]:
            raise ValueError("overlapping transitions")
        total += c["frames"] - t
    if total>MAX_SECONDS*FPS:
        raise ValueError("timeline exceeds 600 seconds")
    fmts = obj.get("formats",["horizontal","vertical"])
    if not isinstance(fmts,list) or not fmts or len(fmts)!=len(set(fmts)) or any(x not in FORMATS for x in fmts):
        raise ValueError("invalid output formats")
    quality = obj.get("quality","full-hd")
    if quality not in ("full-hd","preview"):
        raise ValueError("invalid quality")
    audio = obj.get("audio",{"mode":"source"})
    if not isinstance(audio,dict) or "mode" not in audio:raise ValueError("invalid audio configuration")
    mode = audio["mode"]
    if mode=="mix":
        from studio.audio_mix import validate
        audio=validate(audio,root,total/FPS)
    else:fields(audio,("mode","file","denoise","normalize","gain"),("mode",))
    if mode not in ("master","source","silent","mix"):
        raise ValueError("unknown audio mode")
    if mode == "master":
        source(root,audio.get("file"),(".mp3",".wav",".m4a",".aac",".flac",".ogg"))
    elif "file" in audio:
        raise ValueError("unexpected audio file")
    audio = {**audio,"denoise":boolean(audio.get("denoise",False)),
             "normalize":boolean(audio.get("normalize",False)),"gain":number(audio.get("gain",1),0,2)}
    if mode=="master" and (audio["denoise"] or audio["normalize"] or audio["gain"]!=1):
        raise ValueError("master music is preserved; process externally if desired")
    if mode=="silent" and (audio["denoise"] or audio["normalize"] or audio["gain"]!=1):
        raise ValueError("silent audio cannot be processed")
    result = {"schema":1,"profile":obj["profile"],"formats":fmts,"quality":quality,"clips":clips,"audio":audio,
              "frames":total,"fps":FPS,"duration":total/FPS,"captions":cues(obj.get("captions",[]),total/FPS) if obj.get("caption_mode")!="off" else [],
              "watermark":boolean(obj.get("watermark",True)),"covers":boolean(obj.get("covers",True))}
    if "music_revision" in obj:
        from studio.music_clock import validate_revision
        result["music_revision"]=validate_revision(obj["music_revision"],root,audio,total)
    # Compatible default: legacy timed words keep karaoke, plain cues stay plain.
    # Explicit karaoke never manufactures timings, and off disables burn-in/sidecars.
    mode=obj.get("caption_mode","auto")
    if mode not in ("auto","off","phrase","karaoke"):raise ValueError("invalid caption_mode")
    result["caption_mode"]=mode
    result["segment_frames"]=frames(number(obj.get("segment_seconds",15),1,30))
    from studio.branding import settings
    result["watermark_style"]=settings(obj.get("watermark_style",{}))
    if mode=="off":
        result["captions"]=[]
    elif "lyrics_alignment" in obj:
        al=fields(obj["lyrics_alignment"],("file","reviewed","allow_partial"),("file","reviewed"))
        if audio["mode"]!="master" or result["captions"]:raise ValueError("lyric alignment needs one master and no duplicate captions")
        if not boolean(al["reviewed"]):raise ValueError("lyric alignment must be reviewed before burn-in")
        allow=boolean(al.get("allow_partial",False))
        from studio.lyrics import approved_cues
        p=source(root,al["file"],(".json",))
        result["captions"]=approved_cues(p,Path(root)/audio["file"],total/FPS,allow)
        result["lyrics_alignment"]={"file":str(p.relative_to(Path(root).resolve())),"reviewed":True,"allow_partial":allow}
    if mode=="phrase":
        if "music_revision" in result and not result["captions"]:raise ValueError("fresh phrase cues required after music reclock")
        for cue in result["captions"]:cue.pop("words",None)
    elif mode=="karaoke" and (not result["captions"] or any(not c.get("words") for c in result["captions"])):
        raise ValueError("karaoke requires reviewed word timings for every visible cue")
    if "scene_events" in obj:
        from studio.semantic_motion import resolve_events
        result["scene_events"]=resolve_events(obj["scene_events"],result["captions"],total)
    if "academy" in obj:
        from studio.academy import validate
        result["academy"] = validate(obj["academy"],result["duration"])
    if "media_policy" in obj:
        from studio.stock_policy import policy
        result["media_policy"]=policy(obj["media_policy"],root)
    return result


def load(path):
    path = Path(path)
    if path.stat().st_size > 2*1024*1024:
        raise ValueError("manifest too large")
    return json.loads(path.read_text(encoding="utf-8"),parse_constant=lambda _ : (_ for _ in ()).throw(ValueError("nonfinite JSON")))
