"""Persistent, content-addressed, atomic render checkpoints (local workspace only)."""
import hashlib
import json
import os
import re
import sys
import uuid
import time
from studio.execution import CommandTimeout, RenderPaused, emit
from contextlib import contextmanager
from pathlib import Path
from studio.contract import VERSION, sha256
from studio.media import run

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def engine_fingerprint(brand):
    # Changes to renderer, configuration, assets or FFmpeg cannot reuse stale pixels.
    engine={p.name:sha256(p) for p in sorted(Path(__file__).parent.glob("*.py"))}
    return digest({"version":VERSION,"brand":sha256(brand),"engine":engine,
                   "ffmpeg":run(["ffmpeg","-version"]).decode()})

def signature(plan,inventory,brand):
    return digest({"engine":engine_fingerprint(brand),"plan":plan,"sources":inventory})

def atomic_json(path,obj):
    tmp=path.with_name(path.name+"."+uuid.uuid4().hex+".part")
    with tmp.open("w",encoding="utf-8") as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,sort_keys=True)
        f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)

def cache_root(output,explicit=None):
    output=Path(output).resolve()
    root=Path(explicit).resolve() if explicit else output.parent/("."+output.name+".studio-work")
    if root==output or root.is_relative_to(output) or output.is_relative_to(root):
        raise ValueError("checkpoint directory and output must be disjoint")
    return root

@contextmanager
def lock(root):
    """OS advisory lock releases on crash; never steal a running owner's lock."""
    root.mkdir(parents=True,exist_ok=True)
    with (root/"render.lock").open("a+b") as f:
        if os.name=="nt":
            import msvcrt
            f.seek(0,2)
            if not f.tell(): f.write(b"0");f.flush()
            f.seek(0)
            try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as exc:raise ValueError("render already active") from exc
        else:
            import fcntl
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc:raise ValueError("render already active") from exc
        try:yield
        finally:
            if os.name=="nt":
                f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f,fcntl.LOCK_UN)

class Checkpoints:
    def __init__(self,root,key,budget_seconds=None,attempts=1):
        if not re.fullmatch("[a-f0-9]{64}",key):raise ValueError("invalid checkpoint signature")
        self.work=Path(root)/key
        self.work.mkdir(parents=True,exist_ok=True)
        self.path=self.work/"state.json";self.key=key;self.reused=0;self.built=0
        self.deadline=time.monotonic()+budget_seconds if budget_seconds else None
        if not 1<=attempts<=3:raise ValueError("attempts outside 1–3")
        self.attempts=attempts
        from studio.reuse import ReuseIndex
        self.index=ReuseIndex(root);self.dependency_reused=0
        self.state={"schema":1,"signature":key,"state":"in_progress","artifacts":{}}
        if self.path.exists():
            try:
                obj=json.loads(self.path.read_text(encoding="utf-8"))
                if obj["signature"]==key and isinstance(obj["artifacts"],dict):
                    self.state=obj
            except (ValueError,KeyError,TypeError):pass
        self.state["state"]="in_progress";self.state.pop("error",None);self.save()
        # A prior SIGKILL may leave temp bytes; this work directory is locked by render().
        for path in self.work.iterdir():
            if path.is_file() and not path.is_symlink() and re.search(r"\.[0-9a-f]{32}\.part(?:\.[A-Za-z0-9]+)?$",path.name):
                path.unlink(missing_ok=True)

    def save(self):atomic_json(self.path,self.state)

    def get(self,name,build,validate,dependency=None):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+",name) or name in (".",".."):
            raise ValueError("unsafe checkpoint name")
        path=self.work/name; old=self.state["artifacts"].get(name,{})
        if not isinstance(old,dict):old={}
        if (path.is_file() and not path.is_symlink() and old.get("sha256") and "validation" in old and
                path.stat().st_size==old.get("bytes") and sha256(path)==old["sha256"]):
            self.reused+=1
            print(f"Studio: reutilizado {name}",file=sys.stderr,flush=True)
            return path,old["validation"]
        if self.deadline and time.monotonic()>=self.deadline:
            self.state.update(state="paused",active=None);self.save()
            emit("paused",reason="budget",built=self.built,reused=self.reused)
            raise RenderPaused("render paused at a verified checkpoint; rerun to resume")
        self.state["artifacts"].pop(name,None)
        self.state["active"]=name;self.save()
        emit("artifact_started",artifact=name,built=self.built,reused=self.reused)
        tmp=path.with_name(path.stem+"."+uuid.uuid4().hex+".part"+path.suffix)
        tmp.unlink(missing_ok=True)
        try:
            report=self.index.lookup(dependency,tmp) if dependency else None
            reused=report is not None
            if not reused:
                for attempt in range(1,self.attempts+1):
                    try:
                        build(tmp)
                        report=validate(tmp)
                        break
                    except CommandTimeout:
                        if attempt==self.attempts:raise
                        tmp.unlink(missing_ok=True)
                        emit("retry",artifact=name,attempt=attempt+1)
            if not tmp.is_file() or tmp.stat().st_size<=0:raise ValueError("empty checkpoint")
            os.replace(tmp,path)
            self.state["artifacts"][name]={"sha256":sha256(path),"bytes":path.stat().st_size,"validation":report}
            if reused:
                self.reused+=1;self.dependency_reused+=1
            else:self.built+=1
            self.state["active"]=None;self.save()
            if dependency:self.index.remember(dependency,self.key,name,self.state["artifacts"][name])
            emit("artifact_verified",artifact=name,built=self.built,reused=self.reused,dependency_reused=self.dependency_reused)
            print(f"Studio: guardado {name}",file=sys.stderr,flush=True)
            return path,report
        except BaseException as exc:
            self.state.update(state="interrupted" if isinstance(exc,KeyboardInterrupt) else "failed",
                              error={"type":type(exc).__name__,"artifact":name},active=None)
            self.save()
            raise
        finally:tmp.unlink(missing_ok=True)

    def completed(self):
        self.state.update(state="complete",active=None);self.state.pop("error",None);self.save()

def status(root,key,verify_bytes=True):
    path=Path(root)/key/"state.json"
    if not path.is_file():return {"signature":key,"state":"not_started","artifacts":0,"valid":0}
    try:
        state=json.loads(path.read_text(encoding="utf-8"));items=state["artifacts"]
        if state["signature"]!=key or not isinstance(items,dict):raise ValueError()
    except (ValueError,KeyError,TypeError):
        return {"signature":key,"state":"invalid_journal","artifacts":0,"valid":0}
    valid=0;verified_formats=[]
    for name,record in items.items():
        if not re.fullmatch(r"[A-Za-z0-9_.-]+",name) or name in (".",".."):continue
        p=path.parent/name
        if not isinstance(record,dict):continue
        if p.is_file() and not p.is_symlink() and p.stat().st_size==record.get("bytes") and (not verify_bytes or sha256(p)==record.get("sha256")):
            valid+=1
            if name.endswith("-verified.mp4"):
                verified_formats.append(name.removesuffix("-verified.mp4"))
    return {"signature":key,"state":state["state"],"artifacts":len(items),"valid":valid,"active":state.get("active"),"error":state.get("error"),"timeline_segments":len(state.get("timeline",[])),"byte_verification":verify_bytes,"expected_artifacts":state.get("expected_artifacts"),"verified_formats":verified_formats,"pending_formats":[x for x in state.get("expected_formats",[]) if x not in verified_formats]}
