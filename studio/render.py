"""Non-destructive render of a Studio edit decision list into verified MP4s."""
import json
import shutil
import tempfile
from pathlib import Path
from studio.contract import FPS, FORMATS, sha256
from studio.media import ff, preflight, verify, LOCAL_INPUT
from studio.color import filters
from studio.captions import srt, ass
from studio.concat_clock import write_listing

BRAND=Path(__file__).resolve().parents[1]/"assets/branding/ArturDevs-CodeArt-Blanco-Plata.svg"

def sec(n): return f"{n/FPS:.9f}"

def size_for(name,quality):
    w,h=FORMATS[name]
    return (w,h) if quality=="full-hd" else (w//3,h//3)

def codec():
    return ["-c:v","libx264","-threads","2","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-color_range","tv","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-video_track_timescale","90000"]

def normalize(c, root, work, name, size, i, out=None, *, logo=None, position=None):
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
    vf += ["scale=iw:ih:out_range=tv","format=yuv420p","setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",f"tpad=stop_mode=clone:stop_duration={sec(2)}"]
    out=out or work/f"{name}-{i:03}.mp4"
    args=["-ss",c["in"],*LOCAL_INPUT,"-i",root/c["file"]]
    graph=["[0:v]"+",".join(vf)+"[base]"]; current="base"
    for j,o in enumerate(c["overlays"],1):
        args+=["-protocol_whitelist","file,pipe","-format_whitelist","png_pipe,image2","-i",root/o["file"]]
        width=max(2,round(w*o["width"]/2)*2)
        graph.append(f"[{j}:v]scale={width}:-2,format=rgba[overlay{j}]")
        from studio.semantic_motion import overlay_position
        ox,oy=overlay_position(o,"x"),overlay_position(o,"y")
        graph.append(f"[{current}][overlay{j}]overlay=x='(W-w)*{ox}':y='(H-h)*{oy}':enable='between(t,{o['start']},{o['end']})'[o{j}]")
        current=f"o{j}"
    if name in c["blur"]:
        from studio.mask_motion import blur_geometry
        bx,by,bw,bh=blur_geometry(c["blur"][name],size,c["frames"])
        graph.append(f"[{current}]split[copy][part];[part]crop={bw}:{bh}:x='{bx}':y='{by}',boxblur=luma_radius=min(h\\,w)/6:luma_power=2:chroma_radius=min(ch\\,cw)/6:chroma_power=2[blur];[copy][blur]overlay=x='{bx}':y='{by}'[v]")
        current="v"
    if logo:
        args += ["-i",logo]
        x,y=position
        graph.append(f"[{len(c['overlays'])+1}:v]format=rgba[brand];[{current}][brand]overlay={x}:{y}[marked]")
        graph.append("[marked]setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]")
        current="out"
    args+=["-filter_complex",";".join(graph),"-map",f"[{current}]"]
    ff(*args,"-t",sec(c["frames"]),"-frames:v",c["frames"],"-an",*codec(),out,cwd=work)
    return out

def audio_track(plan,root,work,inventory,out=None):
    a=plan["audio"]; mode=a["mode"]; clips=plan["clips"]
    if mode=="silent": return None
    out=out or work/"common.m4a"
    if mode=="mix":
        from studio.audio_mix import compose
        return compose(a,root,plan["frames"],out)
    if mode=="master":
        # A single encode shared unchanged across every format.
        ff(*LOCAL_INPUT,"-i",root/a["file"],"-map","0:a:0","-af","apad","-t",sec(plan["frames"]),"-ac","2","-ar","48000","-c:a","aac","-b:a","256k",out)
        return out
    import uuid
    audio_work=work/("audio-scratch-"+uuid.uuid4().hex);audio_work.mkdir()
    paths=[]
    for i,c in enumerate(clips):
        p=audio_work/f"a{i:03}.wav"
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
    shutil.rmtree(audio_work)
    return out

def single_pass_eligible(plan):
    # A simple music base has one whole-source piece per cut. Complex
    # timelines keep the recoverable two-pass path; do not weaken its gates.
    return (plan["profile"]=="music" and not plan["captions"] and not plan.get("scene_events") and not plan.get("media_policy") and
            all(not (c["transition"] or c["stabilize"] or c["fade"] or c["overlays"] or c["blur"] or c["lut"] or c["vignette"])
                and c["frames"]<=plan["segment_frames"] for c in plan["clips"]))


def render(plan,root,output,checkpoint_dir=None,*,budget_seconds=None,attempts=1):
    from studio.checkpoint import Checkpoints,cache_root,signature,lock,digest,engine_fingerprint
    from studio.segments import timeline,render_piece
    from studio.branding import build,position,verify_logo
    from studio.media import verify_audio
    from studio.normalization import normalize_recoverable
    root=Path(root).resolve(); output=Path(output).resolve()
    if output.exists(): raise ValueError("output directory must not exist")
    output.parent.mkdir(parents=True,exist_ok=True)
    inventory=preflight(plan,root)
    cache=cache_root(output,checkpoint_dir); engine=engine_fingerprint(BRAND); key=signature(plan,inventory,BRAND)
    with lock(cache):
        if output.exists():raise ValueError("output directory must not exist")
        ck=Checkpoints(cache,key,budget_seconds,attempts);work=ck.work
        # Only the final publication is temporary; expensive verified outputs persist.
        with tempfile.TemporaryDirectory(prefix="studio-publish-",dir=output.parent) as tmp:
            stage=Path(tmp)/"deliverables";stage.mkdir()
            if plan["captions"]:
                (stage/"captions.srt").write_text(srt(plan["captions"]),encoding="utf-8")
            pieces=timeline(plan["clips"],plan["segment_frames"])
            from studio.normalization import eligible
            limit=plan["segment_frames"]
            single_pass=single_pass_eligible(plan)
            normalization_count=0 if single_pass else sum(1+((c["frames"]+limit-1)//limit if c["frames"]>limit and eligible(c,inventory[c["file"]]) else 0) for c in plan["clips"])
            ck.state.update(timeline=pieces,render_path="single-pass" if single_pass else "two-pass",expected_artifacts=(plan["audio"]["mode"]!="silent")+len(plan["formats"])*(normalization_count+len(pieces)+1+plan["watermark"]),
                            expected_formats=plan["formats"])
            ck.save()
            audio=None;reports={}
            if plan["audio"]["mode"]!="silent":
                audio,_=ck.get("common.m4a",lambda p:audio_track(plan,root,work,inventory,p),
                    lambda p:verify_audio(p,plan["frames"]))
            for name in plan["formats"]:
                size=size_for(name,plan["quality"])
                captions=None;logo=None;pos=None;motion=None
                if plan.get("scene_events"):
                    from studio.semantic_motion import title_motion
                    motion=work/f"motion-{name}.ass"
                    motion.write_text(title_motion(plan["scene_events"],size),encoding="utf-8")
                    shutil.copyfile(motion,stage/motion.name)
                if plan["captions"]:
                    captions=work/f"captions-{name}.ass"
                    captions.write_text(ass(plan["captions"],size),encoding="utf-8")
                    shutil.copyfile(captions,stage/captions.name)
                    if plan.get("academy",{}).get("caption_delivery")=="player":captions=None
                if plan["watermark"]:
                    logo,brand_meta=ck.get(f"brand-{name}.png",
                        lambda p:build(BRAND,work,name,size,plan["watermark_style"],p),
                        verify_logo)
                    pos=position(size,brand_meta["pixel_size"],plan["watermark_style"],name)
                done=[]
                if single_pass:
                    # Keep deterministic source orientation and native filter order.
                    # Grade, frame crop and final watermark are composed before
                    # the only H.264 generation, with one checkpoint per cut.
                    for i,c in enumerate(plan["clips"]):
                        source_names=[c["file"]]+([c["lut"]] if c["lut"] else [])+[o["file"] for o in c["overlays"]]
                        dependency=digest({"engine":engine,"stage":"single-pass","format":name,"size":size,
                            "clip":c,"sources":{k:inventory[k] for k in source_names},
                            "logo":sha256(logo) if logo else None,"position":pos})
                        path,_=ck.get(f"{name}-segment-{i:04}.mp4",
                            lambda p:normalize(c,root,work,name,size,i,p,logo=logo,position=pos),
                            lambda p:verify(p,size,c["frames"],False),dependency=dependency)
                        done.append(path)
                else:
                    paths=[]
                    for i,c in enumerate(plan["clips"]):
                        paths.append(normalize_recoverable(ck,c,root,work,name,size,i,
                                                          plan["segment_frames"],inventory,normalize,engine))
                    done=[]
                    for i,piece in enumerate(pieces):
                        used=[piece["clip"]] if piece["kind"]=="body" else [piece["clip"]-1,piece["clip"]]
                        from studio.stock_catalog import credits_for,credit_ass
                        credits=credits_for(plan,piece,inventory);credit=None
                        if credits:
                            credit=work/f"credit-{name}-{i:04}.ass";credit.write_text(credit_ass(credits,size,piece["frames"]),encoding="utf-8")
                        dependency=digest({"engine":engine,"stage":"visual","format":name,"size":size,"piece":piece,
                            "sources":[ck.state["artifacts"][paths[j].name]["sha256"] for j in used],
                            "logo":sha256(logo) if logo else None,"position":pos,
                            "captions":sha256(captions) if captions else None,"motion":sha256(motion) if motion else None,"credit":sha256(credit) if credit else None})
                        path,_=ck.get(f"{name}-segment-{i:04}.mp4",
                            lambda p:render_piece(piece,paths,p,work,size,codec,logo,captions,pos,motion,credit),
                            lambda p:verify(p,size,piece["frames"],False),dependency=dependency)
                        done.append(path)
                listed=work/f"join-{name}.txt"
                # Round cumulative boundaries; individual rounding drifts over long montages.
                if write_listing(listed, ((p, piece["frames"]) for p, piece in zip(done, pieces))) != plan["frames"]:
                    raise ValueError("concat timeline frame count mismatch")
                def mux(p):
                    args=["-f","concat","-safe","1","-i",listed]
                    if audio:args += ["-i",audio]
                    args += ["-map","0:v:0"]+(["-map","1:a:0"] if audio else ["-an"])
                    ff(*args,"-c","copy","-t",sec(plan["frames"]),"-movflags","+faststart","-video_track_timescale","90000",p,cwd=work)
                result,report=ck.get(f"{name}-verified.mp4",mux,
                    lambda p:verify(p,size,plan["frames"],audio is not None))
                reports[name]=report
                shutil.copyfile(result,stage/f"{name}.mp4")
                if plan["covers"]:ff("-i",result,"-frames:v","1",stage/f"{name}.jpg")
            if len({r["audio_hash"] for r in reports.values()})!=1:raise ValueError("audio differs between formats")
            if preflight(plan,root)!=inventory:raise ValueError("source assets changed during render")
            if "media_policy" in plan:
                (stage/"media-credits.json").write_text(json.dumps({k:v["media_metadata"] for k,v in inventory.items() if "media_metadata" in v},ensure_ascii=False,indent=2))
            if "academy" in plan:
                from studio.academy import export
                export(plan["academy"],stage,plan["formats"][0],plan["captions"],plan["duration"])
            (stage/"render-report.json").write_text(json.dumps({"plan":plan,"sources":inventory,"outputs":reports,
                    "checkpoint":{"signature":key,"render_path":"single-pass" if single_pass else "two-pass","segments_per_format":len(pieces),"reused":ck.reused,"built":ck.built,"dependency_reused":ck.dependency_reused}},indent=2,ensure_ascii=False))
            stage.rename(output)
            ck.completed()
    return reports
