"""Local imports and visible credit overlay. The catalogue records reviewed grants, not legal proof."""
import shutil
import tempfile
from pathlib import Path
from studio.contract import sha256
from studio.checkpoint import atomic_json,lock
from studio.stock_policy import grant,catalog,VIDEO_EXTENSIONS
from studio.media import probe,stream,duration,ff

def validate_video(path):
    m=probe(path);v=stream(m,"video")
    if not v or not 0<v["width"]<=8192 or not 0<v["height"]<=8192:raise ValueError("invalid video")
    duration(m,"video");ff("-xerror","-i",path,"-map","0:v:0","-an","-f","null","-")

def register(file,assets,catalogue,metadata):
    grant(metadata)
    assets=Path(assets).resolve();assets.mkdir(parents=True,exist_ok=True)
    catalogue=Path(catalogue)
    if catalogue.is_symlink():raise ValueError("catalogue symlink not allowed")
    catalogue=catalogue.resolve()
    if not catalogue.is_relative_to(assets) or catalogue.suffix!=".json":raise ValueError("catalogue must be inside assets")
    file=Path(file)
    if file.is_symlink() or not file.is_file() or file.suffix.lower() not in VIDEO_EXTENSIONS or not 0<file.stat().st_size<=4*1024**3:
        raise ValueError("unsupported local video")
    digest=sha256(file);name="stock/"+digest+file.suffix.lower();dest=assets/name
    with lock(catalogue.parent):
        rows=catalog(catalogue) if catalogue.exists() else {}
        row={"file":name,"sha256":digest,"bytes":file.stat().st_size,"metadata":metadata}
        if name in rows and rows[name]!=row:raise ValueError("identical bytes have conflicting provenance")
        dest.parent.mkdir(exist_ok=True)
        if not dest.resolve().is_relative_to(assets) or dest.is_symlink():raise ValueError("unsafe stock destination")
        if not dest.exists():
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                stage=Path(tmp)/dest.name
                shutil.copyfile(file,stage)
                if sha256(stage)!=digest:raise ValueError("source changed during copy")
                validate_video(stage)
                stage.rename(dest)
        elif sha256(dest)!=digest:raise ValueError("catalogued asset corrupt")
        elif name not in rows:validate_video(dest)
        rows[name]=row;atomic_json(catalogue,{"schema":1,"entries":list(rows.values())})
        return row

def credits_for(plan,piece,inventory):
    if "media_policy" not in plan:return []
    i=piece["clip"];ids=[i-1,i] if piece["kind"]=="transition" else [i]
    return list(dict.fromkeys(inventory[plan["clips"][j]["file"]]["media_metadata"]["credit"] for j in ids if inventory[plan["clips"][j]["file"]]["media_metadata"]["credit"]))

def credit_ass(credits,size,frames):
    from studio.captions import ass,ass_stamp
    # Distinct visible top-center area; credits survive caption and brand toggles.
    header=ass([],size).replace("WrapStyle: 0","WrapStyle: 0")
    w,h=size; font=max(12,round(min(w,h)*.032)); margin=round(w*.06)
    header=header[:header.index("Style: Default,")]+f"Style: Default,DejaVu Sans,{font},&H00FFFFFF,&H00FFFFFF,&H00121418,&H80000000,0,0,0,0,100,100,0,0,3,2,0,8,{margin},{margin},{round(h*.11)},1\n"+header[header.index("[Events]"):]
    text=r"\N".join(credits)
    return header+f"Dialogue: 0,0:00:00.00,{ass_stamp((frames+1)/30)},Default,,0,0,0,,{text}\n"
