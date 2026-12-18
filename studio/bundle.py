"""Portable private checkpoint archive. No credentials, network or archive execution."""
import hashlib
import json
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path
from studio.checkpoint import lock
from studio.contract import load, sha256, VERSION
from studio.project import MANIFEST, STATE, INPUTS, require, relative, spec_assets, support_assets

MAX_FILES=20000
MAX_BYTES=20*1024**3
INDEX="bundle-index.json"

def checkpoint_files(root):
    cache=root/"checkpoints"
    if not cache.exists():return
    for journal in sorted(cache.glob("[0-9a-f]"*64+"/state.json")):
        if journal.is_symlink():continue
        obj=json.loads(journal.read_text(encoding="utf-8"))
        if obj.get("signature")!=journal.parent.name:continue
        # Keep journal only with validated bytes; incomplete artifacts are rebuilt.
        yield journal
        for name,record in obj.get("artifacts",{}).items():
            p=journal.parent/relative(name)
            if p.parent!=journal.parent or p.is_symlink() or not p.is_file():continue
            if p.stat().st_size==record.get("bytes") and sha256(p)==record.get("sha256"):yield p
    # Reuse references are an optimization; omitting them cannot invalidate recovery.

def files_for(root,mode):
    files={MANIFEST:root/MANIFEST,STATE:root/STATE}
    if (root/INPUTS).is_file():files[INPUTS]=root/INPUTS
    sources={**spec_assets(load(root/MANIFEST),root/"assets"),**support_assets(root)}
    asset_records={f"assets/{name}":{"bytes":p.stat().st_size,"sha256":sha256(p)} for name,p in sources.items()}
    if mode=="full":files.update({f"assets/{name}":p for name,p in sources.items()})
    files.update({p.relative_to(root).as_posix():p for p in checkpoint_files(root)})
    return files,asset_records

def pack(root, output, mode):
    root=require(root);output=Path(output).resolve()
    if mode not in ("full","checkpoints") or output.exists() or output.is_relative_to(root):
        raise ValueError("bundle needs a new destination outside project and valid mode")
    output.parent.mkdir(parents=True,exist_ok=True)
    with lock(root),lock(root/"checkpoints"):
        files,assets=files_for(root,mode)
        entries={name:{"bytes":p.stat().st_size,"sha256":sha256(p)} for name,p in files.items()}
        total=sum(v["bytes"] for v in entries.values())
        if len(entries)>MAX_FILES or total>MAX_BYTES or shutil.disk_usage(output.parent).free<total+1024**2:
            raise ValueError("bundle exceeds file or disk budget")
        with tempfile.TemporaryDirectory(prefix="studio-pack-",dir=output.parent) as temp:
            path=Path(temp)/"bundle.zip"
            with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
                for name,p in files.items():
                    if p.is_symlink() or not p.resolve().is_relative_to(root):raise ValueError("unsafe project file")
                    z.write(p,name)
                z.writestr(INDEX,json.dumps({"schema":1,"version":VERSION,"mode":mode,"files":entries,"assets":assets},ensure_ascii=False))
            # Validate the actual ZIP bytes, not just the source filesystem.
            with zipfile.ZipFile(path) as z:
                for name,record in entries.items():
                    with z.open(name) as stream:
                        if hashlib.file_digest(stream,"sha256").hexdigest()!=record["sha256"]:raise ValueError("source changed during backup")
            path.rename(output)
    return {"bundle":str(output),"mode":mode,"bytes":output.stat().st_size,"sha256":sha256(output),"files":len(entries)}

def allowed(name):
    p=relative(name)
    if name in (MANIFEST,STATE,INPUTS,INDEX):return p
    if p.parts[0]=="assets" and len(p.parts)>1:return p
    if p.parts[0]=="checkpoints" and len(p.parts)==3 and len(p.parts[1])==64 and all(c in "0123456789abcdef" for c in p.parts[1]):return p
    raise ValueError("unexpected bundle member")

def inspect(z):
    entries=z.infolist();names=[info.filename for info in entries]
    if len(names)>MAX_FILES+1 or len(set(names))!=len(names) or INDEX not in names:
        raise ValueError("invalid bundle inventory")
    for info in entries:
        allowed(info.filename)
        if info.is_dir() or stat.S_ISLNK(info.external_attr>>16) or info.compress_type!=zipfile.ZIP_STORED:
            raise ValueError("unsupported bundle member")
    if sum(i.file_size for i in entries)>MAX_BYTES or z.getinfo(INDEX).file_size>8*1024**2:
        raise ValueError("bundle too large")
    index=json.loads(z.read(INDEX))
    if index.get("schema")!=1 or index.get("mode") not in ("full","checkpoints") or set(index["files"])!=set(names)-{INDEX}:
        raise ValueError("bundle index mismatch")
    if not {MANIFEST,STATE}<=set(index["files"]):raise ValueError("incomplete project bundle")
    for name,record in index["files"].items():
        if z.getinfo(name).file_size!=record["bytes"]:raise ValueError("bundle size mismatch")
    for name,record in index["assets"].items():
        p=allowed(name)
        if p.parts[0]!="assets" or type(record["bytes"]) is not int or not 0<=record["bytes"]<=4*1024**3:
            raise ValueError("invalid asset inventory")
        if index["mode"]=="full" and index["files"].get(name)!=record:raise ValueError("missing full bundle asset")
    return index

def restore(bundle, root, assets=None):
    root=Path(root).resolve()
    if root.exists():raise ValueError("restore destination exists")
    root.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(bundle) as z, tempfile.TemporaryDirectory(prefix="studio-restore-",dir=root.parent) as temp:
        index=inspect(z);stage=Path(temp)/"project";stage.mkdir(mode=0o700)
        needed=sum(v["bytes"] for v in index["files"].values())
        if index["mode"]=="checkpoints":
            if assets is None:raise ValueError("checkpoint bundle needs original assets")
            needed+=sum(v["bytes"] for v in index["assets"].values())
        if needed>MAX_BYTES or shutil.disk_usage(root.parent).free<needed+1024**2:raise ValueError("insufficient restore disk space")
        for name,record in index["files"].items():
            dest=stage/allowed(name);dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(name) as src,dest.open("xb") as out:shutil.copyfileobj(src,out,1024**2)
            if sha256(dest)!=record["sha256"]:raise ValueError("bundle checksum mismatch")
        if index["mode"]=="checkpoints":
            assets=Path(assets).resolve()
            for name,record in index["assets"].items():
                src=assets/Path(name).relative_to("assets")
                if not src.is_file() or not src.resolve().is_relative_to(assets) or src.stat().st_size!=record["bytes"] or sha256(src)!=record["sha256"]:
                    raise ValueError("original asset mismatch")
                dest=stage/allowed(name);dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(src,dest)
                if sha256(dest)!=record["sha256"]:raise ValueError("original asset changed")
        (stage/"assets").mkdir(exist_ok=True)
        spec_assets(load(stage/MANIFEST),stage/"assets");support_assets(stage)
        stage.rename(root)
    return {"project":str(root),"restored":True,"source_version":index["version"],"files":len(index["files"])}
