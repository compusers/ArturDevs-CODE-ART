"""Local media inspection and controlled FFmpeg invocation."""
import json
import math
from fractions import Fraction
from pathlib import Path
from studio.contract import source, sha256, FPS

# Disallow playlist / script demuxers and remote protocols for imported media.
LOCAL_FORMATS="mov,matroska,webm,wav,mp3,aac,flac,ogg"
LOCAL_INPUT=["-protocol_whitelist","file,pipe","-format_whitelist",LOCAL_FORMATS]

from studio.execution import command

def run(args, cwd=None, timeout=1800):
    return command(args, cwd=cwd, timeout=timeout)

def ff(*args,cwd=None):
    return run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-progress","pipe:2",
                "-stats_period","2","-y","-filter_threads","1","-filter_complex_threads","1",*args],cwd=cwd)

def probe(path,count=False):
    return json.loads(run(["ffprobe","-v","error",*LOCAL_INPUT,*(["-count_frames"] if count else []),
                           "-show_streams","-show_format","-of","json",str(path)]))

def stream(meta,kind):
    return next((s for s in meta["streams"] if s.get("codec_type")==kind and not s.get("disposition",{}).get("attached_pic")),None)

def duration(meta,kind):
    s = stream(meta,kind)
    if s is None:
        raise ValueError(f"no {kind} stream")
    d = float(s.get("duration") or meta["format"].get("duration") or 0)
    if not math.isfinite(d) or not 0<d<=7200:
        raise ValueError("invalid source duration")
    return d

def preflight(plan,root):
    inventory={}
    for c in plan["clips"]:
        path=source(root,c["file"],(".mp4",".mov",".mkv",".webm",".m4v"))
        if c["file"] not in inventory:
            m=probe(path)
            v=stream(m,"video")
            if not v or not 0<v["width"]<=8192 or not 0<v["height"]<=8192:
                raise ValueError("invalid source video dimensions")
            inventory[c["file"]]={"sha256":sha256(path),"duration":duration(m,"video"),"audio":stream(m,"audio") is not None,"fps":v.get("avg_frame_rate"),"nominal_fps":v.get("r_frame_rate")}
        if c["lut"]:
            p=source(root,c["lut"],(".cube",))
            inventory[c["lut"]]={"sha256":sha256(p),"kind":"lut"}
        for o in c["overlays"]:
            from PIL import Image
            p=source(root,o["file"],(".png",))
            with Image.open(p) as im:
                if im.format!="PNG" or im.width*im.height>12000000: raise ValueError("invalid overlay")
                im.verify()
            inventory[o["file"]]={"sha256":sha256(p),"kind":"overlay"}
        if c["out"]>inventory[c["file"]]["duration"]+.02:
            raise ValueError("clip range outside source")
    if plan["audio"]["mode"]=="mix":
        from studio.audio_mix import inventory as audio_inventory
        audio_inventory(plan["audio"],root,inventory)
    if plan["audio"]["mode"]=="master":
        name=plan["audio"]["file"]
        p=source(root,name,(".mp3",".wav",".m4a",".aac",".flac",".ogg"))
        d=duration(probe(p),"audio")
        # MP3 container padding may differ slightly from actual PCM duration.
        if abs(d-plan["duration"])>0.06:
            raise ValueError(f"master audio/timeline mismatch: {d:.3f}s vs {plan['duration']:.3f}s")
        inventory[name]={"sha256":sha256(p),"duration":d,"audio":True}
    if plan.get("lyrics_alignment"):
        name=plan["lyrics_alignment"]["file"]
        inventory[name]={"sha256":sha256(source(root,name,(".json",))),"kind":"lyric_alignment"}
    if "media_policy" in plan:
        from studio.stock_policy import validate
        validate(plan,root,inventory)
    return inventory

def verify(path, size, count, audio):
    m=probe(path,True)
    v=stream(m,"video")
    a=stream(m,"audio")
    expected=count/FPS
    if (v is None or v["codec_name"]!="h264" or v.get("pix_fmt")!="yuv420p"
        or (v["width"],v["height"])!=size or Fraction(v["avg_frame_rate"])!=FPS
        or int(v.get("nb_read_frames",0))!=count or bool(a)!=audio):
        raise ValueError("output stream mismatch")
    for s in [v]+([a] if a else []):
        if abs(float(s.get("start_time",0)))>.04 or abs(float(s["duration"])-expected)>.05:
            raise ValueError("output clock mismatch")
    if a and a["codec_name"]!="aac":
        raise ValueError("output audio codec mismatch")
    ff("-xerror","-i",path,"-map","0:v:0","-map","0:a:0?","-f","null","-")
    pcm=ff("-i",path,"-map","0:a:0","-f","hash","-hash","sha256","-") if a else b""
    return {"frames":count,"size":size,"duration":expected,"sha256":sha256(path),"audio_hash":pcm.decode().strip(),"decoded":True}

def verify_audio(path,count):
    m=probe(path); a=stream(m,"audio")
    if not a or a["codec_name"]!="aac" or stream(m,"video") or abs(duration(m,"audio")-count/FPS)>.05:
        raise ValueError("audio checkpoint mismatch")
    ff("-xerror","-i",path,"-map","0:a:0","-f","null","-")
    return {"duration":duration(m,"audio"),"sha256":sha256(path)}
