"""Bounded multi-track audio render for narration, music and SFX."""
from pathlib import Path
from studio.contract import fields,number,boolean,source
from studio.media import ff,LOCAL_INPUT,probe,duration
RATE=48000
EXTENSIONS=(".mp3",".wav",".m4a",".aac",".flac",".ogg")

def validate(audio,root,timeline):
    fields(audio,("mode","tracks","gain","normalize","denoise","ducking"),("mode","tracks"))
    tracks=audio["tracks"]
    if not isinstance(tracks,list) or not 1<=len(tracks)<=12:
        raise ValueError("mix requires 1–12 audio tracks")
    items=[]
    for t in tracks:
        fields(t,("file","role","start","in","out","gain","fade_in","fade_out"),("file","role","start","in","out"))
        p=source(root,t["file"],EXTENSIONS)
        role=t["role"]
        if role not in ("voice","music","sfx"):raise ValueError("invalid audio track role")
        start=round(number(t["start"],0,timeline)*RATE)
        first=round(number(t["in"],0,7200)*RATE)
        last=round(number(t["out"],0,7200)*RATE)
        length=last-first
        if length<480 or start+length>round(timeline*RATE):raise ValueError("audio track outside timeline")
        fade_in=round(number(t.get("fade_in",0),0,length/RATE)*RATE)
        fade_out=round(number(t.get("fade_out",0),0,length/RATE)*RATE)
        if fade_in+fade_out>length:raise ValueError("audio fades overlap")
        items.append({"file":str(p.relative_to(Path(root).resolve())),"role":role,"start_sample":start,
                      "first_sample":first,"samples":length,"gain":number(t.get("gain",1),0,2),
                      "fade_in_samples":fade_in,"fade_out_samples":fade_out})
    ducking=boolean(audio.get("ducking",False))
    if ducking and not {"voice","music"}<={t["role"] for t in items}:
        raise ValueError("ducking requires voice and music tracks")
    return {"mode":"mix","tracks":items,"ducking":ducking,"gain":number(audio.get("gain",1),0,2),
            "normalize":boolean(audio.get("normalize",False)),"denoise":boolean(audio.get("denoise",False))}

def inventory(audio,root,known):
    from studio.contract import sha256
    for t in audio["tracks"]:
        file=t["file"];p=source(root,file,EXTENSIONS)
        if file not in known:
            known[file]={"sha256":sha256(p),"duration":duration(probe(p),"audio"),"audio":True}
        elif "audio_duration" not in known[file]:
            known[file]["audio_duration"]=duration(probe(p),"audio")
        length=known[file].get("audio_duration",known[file]["duration"])
        if (t["first_sample"]+t["samples"])/RATE>length+.02:
            raise ValueError("audio track exceeds source")

def compose(audio,root,total_frames,out):
    total=total_frames*RATE//30
    args=[];graph=[];buses={}
    for i,t in enumerate(audio["tracks"]):
        # Input seeking is decoded, followed by explicit sample-domain trim.
        args += ["-ss",f"{t['first_sample']/RATE:.9f}",*LOCAL_INPUT,"-i",root/t["file"]]
        length=t["samples"]
        fx=["aresample=48000","aformat=sample_fmts=fltp:channel_layouts=stereo",
            f"atrim=end_sample={length}","asetpts=PTS-STARTPTS",f"volume={t['gain']}"]
        if t["fade_in_samples"]:fx.append(f"afade=t=in:ss=0:ns={t['fade_in_samples']}")
        if t["fade_out_samples"]:
            fx.append(f"afade=t=out:ss={length-t['fade_out_samples']}:ns={t['fade_out_samples']}")
        if audio["denoise"] and t["role"]=="voice":fx.append("afftdn")
        fx += [f"adelay={t['start_sample']}S:all=1",f"apad=whole_len={total}",f"atrim=end_sample={total}"]
        label=f"track{i}"
        graph.append(f"[{i}:a:0]"+",".join(fx)+f"[{label}]")
        buses.setdefault(t["role"],[]).append(label)
    def mix(labels,label):
        if len(labels)==1:return labels[0]
        graph.append("".join(f"[{x}]" for x in labels)+f"amix=inputs={len(labels)}:normalize=0:duration=longest[{label}]")
        return label
    buses={role:mix(labels,role+"bus") for role,labels in buses.items()}
    if audio["ducking"]:
        voice,music=buses["voice"],buses["music"]
        graph.append(f"[{voice}]asplit=2[voiceout][detector]")
        graph.append(f"[{music}][detector]sidechaincompress=threshold=0.03:ratio=6:attack=25:release=250[ducked]")
        buses["voice"],buses["music"]="voiceout","ducked"
    current=mix(list(buses.values()),"busmix")
    fx=[f"volume={audio['gain']}"]
    if audio["normalize"]:fx.append("loudnorm=I=-16:TP=-1.5:LRA=11")
    fx += ["aresample=48000","alimiter=limit=0.95:latency=1",f"apad=whole_len={total}",f"atrim=end_sample={total}"]
    graph.append(f"[{current}]"+",".join(fx)+"[out]")
    ff(*args,"-filter_complex",";".join(graph),"-map","[out]","-t",f"{total/RATE:.9f}","-ac","2","-ar",RATE,"-c:a","aac","-b:a","256k",out)
    return out
