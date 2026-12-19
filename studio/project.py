"""Private, portable project lifecycle on top of the existing render contract."""
import json
import shutil
import tempfile
from pathlib import Path
from studio.checkpoint import atomic_json, lock, signature, status
from studio.contract import load, resolve, sha256, source, VERSION
from studio.execution import RenderPaused
from studio.media import preflight, verify
from studio.render import BRAND, render

MANIFEST="project.json"
STATE="project-state.json"
INPUTS="project-inputs.json"

def asset_names(spec):
    """Enumerate only explicitly referenced inputs, never an entire user directory."""
    extensions={}
    for clip in spec["clips"]:
        extensions[clip["file"]]=(".mp4",".mov",".mkv",".webm",".m4v")
        if clip.get("lut"):extensions[clip["lut"]]=(".cube",)
        for overlay in clip.get("overlays",[]):extensions[overlay["file"]]=(".png",)
    audio=spec.get("audio",{})
    if audio.get("mode")=="master":
        from studio.music_clock import EXTENSIONS
        extensions[audio["file"]]=EXTENSIONS
    if audio.get("mode")=="mix":
        from studio.audio_mix import EXTENSIONS
        for track in audio["tracks"]:extensions[track["file"]]=EXTENSIONS
    if spec.get("lyrics_alignment"):extensions[spec["lyrics_alignment"]["file"]]=(".json",)
    if spec.get("media_policy"):extensions[spec["media_policy"]["catalog"]]=(".json",)
    return extensions

def relative(name):
    if not isinstance(name,str) or not name or "\\" in name or ":" in name or any(ord(c)<32 for c in name):
        raise ValueError("unsafe portable path")
    p=Path(name)
    if p.is_absolute() or ".." in p.parts or p.as_posix()!=name or name==".":
        raise ValueError("unsafe portable path")
    return p

def spec_assets(spec, root):
    # Allow drafts to be saved without lyric timing/review; render still enforces them.
    if not isinstance(spec,dict) or spec.get("schema")!=1 or not isinstance(spec.get("clips"),list) or not 1<=len(spec["clips"])<=80:
        raise ValueError("invalid project EDL")
    draft={**spec,"caption_mode":"off"}
    draft.pop("music_revision",None)
    # Word-anchored visual events are validated against the final reviewed cues at render.
    draft.pop("scene_events",None)
    resolve(draft,root)
    return {name:source(root,str(relative(name)),ext) for name,ext in asset_names(spec).items()}

def require(root):
    root=Path(root).resolve()
    if not (root/MANIFEST).is_file() or not (root/"assets").is_dir():
        raise ValueError("Studio project not initialized")
    return root

def initialize(manifest, assets, root, extras=()):
    root=Path(root).resolve()
    if root.exists():raise ValueError("project destination exists")
    spec=load(manifest);files=spec_assets(spec,assets)
    if len(extras)>20:raise ValueError("too many support files")
    for name in extras:
        p=source(assets,str(relative(name)),(".txt",".json",".srt",".vtt"))
        if p.stat().st_size>2*1024**2:raise ValueError("support file too large")
        files[name]=p
    root.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="studio-init-",dir=root.parent) as temp:
        stage=Path(temp)/"project";stage.mkdir(mode=0o700)
        (stage/"assets").mkdir()
        for name,src in files.items():
            dest=stage/"assets"/relative(name);dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dest)
            if sha256(src)!=sha256(dest):raise ValueError("asset changed during import")
        atomic_json(stage/MANIFEST,spec)
        atomic_json(stage/INPUTS,{"schema":1,"files":sorted(set(extras))})
        atomic_json(stage/STATE,{"schema":1,"version":VERSION,"state":"ready","manifest_sha256":sha256(stage/MANIFEST)})
        stage.rename(root)
    return {"state":"ready","assets":len(files),"project":str(root)}

def support_assets(root):
    path=root/INPUTS
    if not path.is_file():return {}
    obj=load(path)
    if obj.get("schema")!=1 or not isinstance(obj.get("files"),list) or len(obj["files"])>20:
        raise ValueError("invalid supporting asset inventory")
    result={}
    for name in obj["files"]:
        p=source(root/"assets",str(relative(name)),(".txt",".json",".srt",".vtt"))
        if p.stat().st_size>2*1024**2:raise ValueError("support file too large")
        result[name]=p
    return result

def revise(root,manifest):
    root=require(root)
    with lock(root):
        spec=load(manifest);spec_assets(spec,root/"assets")
        atomic_json(root/MANIFEST,spec)
        atomic_json(root/STATE,{"schema":1,"version":VERSION,"state":"ready","manifest_sha256":sha256(root/MANIFEST)})
    return {"state":"ready","project":str(root)}

def run_identity(root):
    plan=resolve(load(root/MANIFEST),root/"assets")
    key=signature(plan,preflight(plan,root/"assets"),BRAND)
    return plan,key

def project_status(root, deep=False):
    root=require(root)
    state=json.loads((root/STATE).read_text(encoding="utf-8"))
    if state.get("manifest_sha256") and state["manifest_sha256"]!=sha256(root/MANIFEST):
        return {"schema":1,"version":VERSION,"state":"ready","reason":"manifest_changed"}
    if state.get("state")=="running":
        try:
            with lock(root):state["state"]="interrupted"
        except ValueError:pass   # active lock; retain running state
    key=state.get("signature")
    if key and isinstance(key,str) and len(key)==64 and all(c in "0123456789abcdef" for c in key):
        journal=status(root/"checkpoints",key,verify_bytes=deep)
        state["checkpoint"]=journal
        state["output_exists"]=(root/"deliveries"/key/"render-report.json").is_file()
        if state["state"]=="complete" and not state["output_exists"]:
            state["state"]="ready_to_publish"
    return state

def verify_delivery(root,key,plan):
    dest=root/"deliveries"/key
    report=json.loads((dest/"render-report.json").read_text(encoding="utf-8"))
    if report["checkpoint"]["signature"]!=key:raise ValueError("delivery signature mismatch")
    for name in plan["formats"]:
        path=dest/(name+".mp4");record=report["outputs"][name]
        if sha256(path)!=record["sha256"]:raise ValueError("delivery corrupt; preserve and export from checkpoints")
        if not record.get("decoded"):raise ValueError("delivery not verified")
    return report["outputs"]

def run_project(root, **options):
    root=require(root)
    with lock(root):
        plan,key=run_identity(root)
        out=root/"deliveries"/key
        state={"schema":1,"version":VERSION,"state":"running","signature":key,"manifest_sha256":sha256(root/MANIFEST)}
        atomic_json(root/STATE,state)
        try:
            result=verify_delivery(root,key,plan) if out.exists() else render(
                plan,root/"assets",out,root/"checkpoints",**options)
        except BaseException as exc:
            state["state"]="paused" if isinstance(exc,RenderPaused) else "interrupted" if isinstance(exc,KeyboardInterrupt) else "failed"
            state["error"]=type(exc).__name__;atomic_json(root/STATE,state)
            raise
        state["state"]="complete";atomic_json(root/STATE,state)
        return {"state":"complete","signature":key,"output":str(out),"outputs":result}

def export_verified(root,destination):
    """Export available verified formats without waiting for the other formats."""
    root=require(root);destination=Path(destination).resolve()
    if destination.exists():raise ValueError("export destination exists")
    with lock(root),lock(root/"checkpoints"):
        plan,key=run_identity(root)
        work=root/"checkpoints"/key
        journal=json.loads((work/"state.json").read_text(encoding="utf-8"))
        if journal["signature"]!=key:raise ValueError("checkpoint signature mismatch")
        destination.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="studio-partial-",dir=destination.parent) as tmp:
            stage=Path(tmp)/"partial";stage.mkdir()
            outputs={}
            from studio.render import size_for
            for name in plan["formats"]:
                filename=name+"-verified.mp4";record=journal["artifacts"].get(filename)
                path=work/filename
                if not record or not path.is_file() or path.is_symlink() or sha256(path)!=record["sha256"]:continue
                to=stage/(name+".mp4");shutil.copyfile(path,to)
                outputs[name]=verify(to,size_for(name,plan["quality"]),plan["frames"],plan["audio"]["mode"]!="silent")
            if not outputs:raise ValueError("no verified formats yet")
            atomic_json(stage/"partial-report.json",{"signature":key,"outputs":outputs,
                        "pending":[n for n in plan["formats"] if n not in outputs]})
            stage.rename(destination)
    return {"formats":list(outputs),"destination":str(destination)}
