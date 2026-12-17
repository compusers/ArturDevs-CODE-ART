"""Non-destructive render of a Studio edit decision list into verified MP4s."""
import json
import shutil
import tempfile
from pathlib import Path
from studio.contract import FPS, FORMATS, sha256
from studio.media import ff, preflight, verify, LOCAL_INPUT
from studio.color import filters
from studio.captions import srt, ass

BRAND=Path(__file__).resolve().parents[1]/"assets/branding/ArturDevs-CodeArt-Blanco-Plata.svg"

def sec(n): return f"{n/FPS:.9f}"

def size_for(name,quality):
    w,h=FORMATS[name]
    return (w,h) if quality=="full-hd" else (w//3,h//3)

def codec():
    return ["-c:v","libx264","-threads","2","-preset","veryfast","-crf","19","-pix_fmt","yuv420p"]

def normalize(c, root, work, name, size, i):
    w,h=size
    x,y=c["focus"].get(name,[.5,.5])
    vf=[f"setpts=(PTS-STARTPTS)/{c['speed']}",f"fps={FPS}"]
    if c["stabilize"]: vf.append("deshake")
    vf += [f"scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2",
           f"crop={w}:{h}:(iw-ow)*{x}:(ih-oh)*{y}","setsar=1"]
    vf += filters(c["color"],c["intensity"])
    adj=c["adjust"]
    vf.append(f"eq=brightness={adj['brightness']}:contrast={adj['contrast']}:saturation={adj['saturation']}:gamma={adj['gamma']}")
    if c["lut"]:
        lut_path=work/f"grade-{i:03}.cube"
        shutil.copyfile(root/c["lut"],lut_path)
        vf.append("lut3d="+lut_path.name)
    if c["vignette"]: vf.append("vignette=PI/5")
    if c["fade"]:
        vf += [f"fade=in:s=0:n={c['fade']}",f"fade=out:s={c['frames']-c['fade']}:n={c['fade']}"]
    vf += ["format=yuv420p",f"tpad=stop_mode=clone:stop_duration={sec(2)}"]
    out=work/f"{name}-{i:03}.mp4"
    args=["-ss",c["in"],*LOCAL_INPUT,"-i",root/c["file"]]
    graph=["[0:v]"+",".join(vf)+"[base]"]; current="base"
    for j,o in enumerate(c["overlays"],1):
        args+=["-protocol_whitelist","file,pipe","-format_whitelist","png_pipe,image2","-i",root/o["file"]]
        width=max(2,round(w*o["width"]/2)*2)
        graph.append(f"[{j}:v]scale={width}:-2,format=rgba[overlay{j}]")
        graph.append(f"[{current}][overlay{j}]overlay=(W-w)*{o['x']}:(H-h)*{o['y']}:enable='between(t,{o['start']},{o['end']})'[o{j}]")
        current=f"o{j}"
    if name in c["blur"]:
        bx,by,bw,bh=c["blur"][name]
        bw,bh=max(2,int(bw*w)//2*2),max(2,int(bh*h)//2*2)
        bx,by=min(w-bw,int(bx*w)//2*2),min(h-bh,int(by*h)//2*2)
        graph.append(f"[{current}]split[copy][part];[part]crop={bw}:{bh}:{bx}:{by},boxblur=luma_radius=min(h\\,w)/6:luma_power=2:chroma_radius=min(ch\\,cw)/6:chroma_power=2[blur];[copy][blur]overlay={bx}:{by}[v]")
        current="v"
    args+=["-filter_complex",";".join(graph),"-map",f"[{current}]"]
    ff(*args,"-t",sec(c["frames"]),"-frames:v",c["frames"],"-an",*codec(),out,cwd=work)
    return out

def combine_video(paths,clips,work,name):
    out=work/f"{name}-joined.mp4"
    if len(paths)==1:
        shutil.copyfile(paths[0],out)
        return out
    if not any(c["transition"] for c in clips):
        listed=work/"join.txt"
        listed.write_text("".join(f"file '{p.name}'\n" for p in paths))
        ff("-f","concat","-safe","1","-i",listed,"-c","copy",out)
        return out
    args=[a for p in paths for a in ("-i",p)]
    graph=[f"[{i}:v]setpts=PTS-STARTPTS,fps=30,settb=1/30[v{i}]" for i in range(len(paths))]
    current="v0"; elapsed=clips[0]["frames"]
    for i,c in enumerate(clips[1:],1):
        t=c["transition"]; label=f"j{i}"
        if t:
            graph.append(f"[{current}][v{i}]xfade=transition={c['transition_kind']}:duration={sec(t)}:offset={sec(elapsed-t)}[{label}]")
        else:
            graph.append(f"[{current}][v{i}]concat=n=2:v=1:a=0,fps=30,settb=1/30[{label}]")
        current=label; elapsed+=c["frames"]-t
    ff(*args,"-filter_complex",";".join(graph),"-map",f"[{current}]","-r",FPS,
       "-frames:v",elapsed,*codec(),out)
    return out

def audio_track(plan,root,work,inventory):
    a=plan["audio"]; mode=a["mode"]; clips=plan["clips"]
    if mode=="silent": return None
    out=work/"common.m4a"
    if mode=="master":
        # A single encode shared unchanged across every format.
        ff(*LOCAL_INPUT,"-i",root/a["file"],"-map","0:a:0","-af","apad","-t",sec(plan["frames"]),"-ac","2","-ar","48000","-c:a","aac","-b:a","256k",out)
        return out
    paths=[]
    for i,c in enumerate(clips):
        p=work/f"a{i:03}.wav"
        if inventory[c["file"]]["audio"]:
            af=f"atempo={c['speed']},volume={c['gain']},apad"
            ff("-ss",c["in"],*LOCAL_INPUT,"-i",root/c["file"],"-map","0:a:0","-af",af,"-t",sec(c["frames"]),"-ar","48000","-ac","2",p)
        else:
            ff("-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-t",sec(c["frames"]),p)
        paths.append(p)
    args=[x for p in paths for x in ("-i",p)]
    graph=[]; current="0:a"
    for i,c in enumerate(clips[1:],1):
        label=f"a{i}"
        operation=f"acrossfade=d={sec(c['transition'])}:c1=tri:c2=tri" if c["transition"] else "concat=n=2:v=0:a=1"
        graph.append(f"[{current}][{i}:a]{operation}[{label}]"); current=label
    fx=[f"volume={a['gain']}"]
    if a["denoise"]: fx.append("afftdn")
    if a["normalize"]: fx.append("loudnorm=I=-16:TP=-1.5:LRA=11")
    fx.extend(["alimiter=limit=0.95","apad"])
    graph.append(f"[{current}]{','.join(fx)}[mix]")
    ff(*args,"-filter_complex",";".join(graph),"-map","[mix]","-t",sec(plan["frames"]),"-ar","48000","-ac","2","-c:a","aac","-b:a","256k",out)
    return out

def finish(joined,audio,work,stage,name,size,plan):
    dest=stage/f"{name}.mp4"; w,h=size
    args=["-i",joined]; graph=[]
    if plan["watermark"]:
        logo=work/"brand.png"
        if not logo.exists(): ff("-i",BRAND,"-frames:v","1",logo)
        args += ["-i",logo]
        graph.append(f"[1:v]scale={max(48,w//9)}:-1[logo];[0:v][logo]overlay=W-w-{max(8,w//40)}:H-h-{max(8,h//40)}[branded]")
    current="branded" if graph else "0:v"
    if plan["captions"]:
        graph.append(f"[{current}]ass=captions.ass[captioned]")
        current="captioned"
    if audio: args += ["-i",audio]
    if graph: args += ["-filter_complex",";".join(graph),"-map",f"[{current}]",*codec()]
    else: args += ["-map","0:v:0","-c:v","copy"]
    args += ["-map",f"{2 if plan['watermark'] else 1}:a:0","-c:a","copy"] if audio else ["-an"]
    ff(*args,"-t",sec(plan["frames"]),"-movflags","+faststart",dest,cwd=work)
    report=verify(dest,size,plan["frames"],audio is not None)
    if plan["covers"]:
        # Extract actual first frame; no fake independent teaser.
        ff("-i",dest,"-frames:v","1",stage/f"{name}.jpg")
    return report

def render(plan,root,output):
    root=Path(root).resolve(); output=Path(output).resolve()
    if output.exists(): raise ValueError("output directory must not exist")
    output.parent.mkdir(parents=True,exist_ok=True)
    inventory=preflight(plan,root)
    with tempfile.TemporaryDirectory(prefix="studio-",dir=output.parent) as tmp:
        work=Path(tmp); stage=work/"deliverables"; stage.mkdir()
        (work/"captions.srt").write_text(srt(plan["captions"]),encoding="utf-8")
        if plan["captions"]: shutil.copyfile(work/"captions.srt",stage/"captions.srt")
        audio=audio_track(plan,root,work,inventory); reports={}
        for name in plan["formats"]:
            size=size_for(name,plan["quality"])
            if plan["captions"]:
                (work/"captions.ass").write_text(ass(plan["captions"],size),encoding="utf-8")
                shutil.copyfile(work/"captions.ass",stage/f"captions-{name}.ass")
            paths=[normalize(c,root,work,name,size,i) for i,c in enumerate(plan["clips"])]
            joined=combine_video(paths,plan["clips"],work,name)
            reports[name]=finish(joined,audio,work,stage,name,size,plan)
            for p in paths+[joined]: p.unlink()
        if len({r["audio_hash"] for r in reports.values()})!=1:
            raise ValueError("audio differs between formats")
        if preflight(plan,root)!=inventory:
            raise ValueError("source assets changed during render")
        if "academy" in plan:
            from studio.academy import export
            export(plan["academy"],stage,plan["formats"][0])
        (stage/"render-report.json").write_text(json.dumps({"plan":plan,"sources":inventory,"outputs":reports},indent=2,ensure_ascii=False))
        stage.rename(output)
    return reports
