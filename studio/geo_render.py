"""Recoverable local geospatial video generation using existing exact clocks and checkpoints."""
import json,shutil,tempfile
from pathlib import Path
from studio.contract import sha256
from studio.checkpoint import Checkpoints,cache_root,signature,lock,atomic_json
from studio.concat_clock import write_listing
from studio.render import BRAND,size_for,codec,sec
from studio.media import ff,verify
from studio.geo_contract import resolve_geo
from studio.geo_draw import paint

def make_segment(plan,size,begin,count,out,work):
    with tempfile.TemporaryDirectory(prefix="geo-frames-",dir=work) as t:
        root=Path(t)
        for i in range(count):paint(plan,size,begin+i).save(root/f"frame-{i:04}.png",compress_level=1)
        ff("-framerate",30,"-i",root/"frame-%04d.png","-frames:v",count,"-an",*codec(),out)

def generate(obj,assets,output,checkpoint=None,budget_seconds=None):
    plan=resolve_geo(obj,assets);output=Path(output).resolve()
    if output.exists():raise ValueError("geo output exists")
    output.parent.mkdir(parents=True,exist_ok=True)
    cache=cache_root(output,checkpoint);key=signature(plan,{"dataset":plan["dataset_sha256"]},BRAND)
    with lock(cache):
        ck=Checkpoints(cache,key,budget_seconds,1);work=ck.work
        with tempfile.TemporaryDirectory(prefix="geo-publish-",dir=output.parent) as t:
            stage=Path(t)/"delivery";stage.mkdir();reports={}
            for fmt in plan["formats"]:
                size=size_for(fmt,plan["quality"]);parts=[]
                for i,start in enumerate(range(0,plan["frames"],60)):
                    n=min(60,plan["frames"]-start)
                    p,_=ck.get(f"{fmt}-geo-{i:04}.mp4",lambda p:make_segment(plan,size,start,n,p,work),lambda p:verify(p,size,n,False))
                    parts.append((p,n))
                listing=work/f"{fmt}-geo-join.txt";assert write_listing(listing,parts)==plan["frames"]
                p,r=ck.get(f"{fmt}-geo-verified.mp4",lambda p:ff("-f","concat","-safe","1","-i",listing,"-map","0:v:0","-c","copy","-t",sec(plan["frames"]),"-movflags","+faststart",p,cwd=work),lambda p:verify(p,size,plan["frames"],False))
                dest=stage/f"{fmt}.mp4";shutil.copyfile(p,dest)
                components=[{"sha256":plan["dataset_sha256"],"metadata":plan["dataset_metadata"]}]
                if plan.get("terrain"):components.append({"sha256":plan["terrain"]["sha256"],"metadata":plan["terrain"]["metadata"]})
                metadata={**plan["metadata"],"asset_id":f"geo-{key[:24]}-{fmt}","components":components};atomic_json(stage/f"{fmt}-metadata.json",metadata)
                reports[fmt]=r
            if sha256(Path(assets)/plan["dataset"])!=plan["dataset_sha256"]:raise ValueError("dataset changed during render")
            if plan.get("terrain") and sha256(Path(assets)/plan["terrain"]["file"])!=plan["terrain"]["sha256"]:raise ValueError("terrain changed during render")
            report={"mode":plan["mode"],"source":plan["dataset"],"source_sha256":plan["dataset_sha256"],"frames":plan["frames"],"outputs":reports,"signature":key,"reused":ck.reused,"built":ck.built,"terrain":{k:plan["terrain"][k] for k in ("file","sha256","metadata")} if plan.get("terrain") else None,"cartography":"stylized from supplied geometry; not satellite imagery"}
            atomic_json(stage/"geo-report.json",report);stage.rename(output);ck.completed()
    return report
