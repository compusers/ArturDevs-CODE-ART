"""Sequential, journaled local production queue over verified Studio projects."""
import math
import time
import re
from pathlib import Path
from studio.contract import fields,load,sha256,VERSION
from studio.checkpoint import atomic_json,lock,digest
from studio.execution import emit,policy,RenderPaused
from studio.project import relative,require,run_project

def jobs(manifest,workspace):
    fields(manifest,("schema","jobs"),("schema","jobs"))
    if type(manifest["schema"])!=int or manifest["schema"]!=1:
        raise ValueError("invalid batch schema")
    items=manifest["jobs"]
    if not isinstance(items,list) or not 1<=len(items)<=25:
        raise ValueError("batch requires 1–25 projects")
    workspace=Path(workspace).resolve()
    results=[];ids=set();roots=set()
    for item in items:
        fields(item,("id","project"),("id","project"))
        ident=item["id"]
        if not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}",ident) or ident in ids:
            raise ValueError("invalid or duplicate batch id")
        path=workspace/relative(item["project"])
        project=require(path)
        if not project.is_relative_to(workspace) or project in roots or any(project.is_relative_to(r) or r.is_relative_to(project) for r in roots):
            raise ValueError("batch paths must be distinct projects inside workspace")
        if path.is_symlink():raise ValueError("batch project symlink forbidden")
        ids.add(ident);roots.add(project);results.append((ident,project))
    return results

def run(manifest,workspace,journal,budget_seconds=None,command_timeout=1200,continue_on_error=False):
    if budget_seconds is not None and not 1<=budget_seconds<=86400:
        raise ValueError("invalid batch budget")
    if not 1<=command_timeout<=3600:raise ValueError("invalid command timeout")
    entries=jobs(manifest,workspace);journal=Path(journal).resolve()
    if any(journal.is_relative_to(p) or p.is_relative_to(journal) for _,p in entries):
        raise ValueError("batch journal and projects must be disjoint")
    key=digest({"manifest":manifest,"workspace":str(Path(workspace).resolve()),"version":VERSION})
    deadline=time.monotonic()+budget_seconds if budget_seconds else None
    with lock(journal):
        path=journal/"batch-state.json"
        if path.exists():
            old=load(path)
            if old.get("signature")!=key:raise ValueError("batch journal belongs to different manifest, workspace or version")
        state={"schema":1,"version":VERSION,"signature":key,"state":"running","jobs":{}}
        atomic_json(path,state)
        for ident,project in entries:
            remaining=math.ceil(deadline-time.monotonic()) if deadline else None
            if remaining is not None and remaining<=0:
                state["state"]="paused";break
            state["jobs"][ident]={"state":"running"}
            atomic_json(path,state);emit("batch_job",job=ident,state="running")
            try:
                with policy(min(command_timeout,remaining) if remaining else command_timeout):
                    result=run_project(project,budget_seconds=remaining)
                state["jobs"][ident]={"state":"complete","signature":result["signature"],"output":result["output"]}
                emit("batch_job",job=ident,state="complete")
            except RenderPaused:
                state["jobs"][ident]={"state":"paused"};state["state"]="paused";break
            except KeyboardInterrupt:
                state["jobs"][ident]={"state":"interrupted"};state["state"]="interrupted";atomic_json(path,state);raise
            except (ValueError,OSError,RuntimeError,TypeError,KeyError) as exc:
                state["jobs"][ident]={"state":"failed","error":type(exc).__name__}
                state["state"]="failed"
                if not continue_on_error:break
            finally:
                atomic_json(path,state)
        if len(state["jobs"])==len(entries) and all(x["state"]=="complete" for x in state["jobs"].values()):
            state["state"]="complete"
        elif state["state"]=="running":state["state"]="paused"
        for ident,_ in entries:state["jobs"].setdefault(ident,{"state":"pending"})
        atomic_json(path,state)
    return state
