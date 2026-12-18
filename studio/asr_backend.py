"""Explicit, integrity-bound offline ASR selection and recoverable transcript."""
import importlib.metadata
import math
import time
import re
import sys
import json
from pathlib import Path
from studio.contract import sha256,MAX_SECONDS
from studio.checkpoint import Checkpoints,atomic_json,digest,lock
from studio.execution import command,CommandTimeout,RenderPaused
from studio.lyrics import read_json,validate_transcript
from studio.media import probe,duration

REQUIRED={"model.bin","tokenizer.json","config.json"}

def verify_model(root, manifest):
    """Require all model bytes to match an operator-provided trusted manifest."""
    root=Path(root)
    if not root.is_dir() or root.is_symlink():raise ValueError("ASR local model directory required")
    root=root.resolve();spec=read_json(manifest);files=spec.get("files") if isinstance(spec,dict) else None
    if not isinstance(files,dict) or spec.get("schema")!=1 or not REQUIRED<=set(files) or not 3<=len(files)<=16:
        raise ValueError("ASR requires a complete SHA-256 manifest")
    if set(files)!={p.name for p in root.iterdir()}:raise ValueError("ASR model inventory differs from manifest")
    total=0
    for name,expected in files.items():
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.(bin|json|txt)",name) or not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):
            raise ValueError("invalid ASR model manifest entry")
        p=root/name
        if not p.is_file() or p.is_symlink():raise ValueError("unsafe ASR model member")
        size=p.stat().st_size
        total+=size
        if not 0<size<=4*1024**3 or total>5*1024**3 or (name.endswith((".json",".txt")) and size>64*1024**2):
            raise ValueError("ASR model exceeds size budget")
        if sha256(p)!=expected:raise ValueError("ASR model hash mismatch")
    return digest(files)

def readiness(root=None,manifest=None):
    try:version=importlib.metadata.version("faster-whisper")
    except importlib.metadata.PackageNotFoundError:version=None
    state={"backend":"faster-whisper","runtime_version":version,"weights_verified":False,
           "ready_to_attempt":False,"network":False,"reason":None}
    if root is None or manifest is None:
        state["reason"]="explicit local ASR model directory and SHA-256 manifest required";return state
    if not version:
        state["reason"]="optional local faster-whisper runtime unavailable";return state
    try:signature=verify_model(root,manifest)
    except (ValueError,OSError) as exc:
        state["reason"]=str(exc);return state
    state.update(weights_verified=True,ready_to_attempt=True,model_signature=signature)
    return state

def transcribe(audio,root,manifest,cache,language="es",budget_seconds=None):
    if budget_seconds is not None and not 1<=budget_seconds<=3600:raise ValueError("invalid ASR budget")
    if not re.fullmatch(r"[a-z]{2,3}",language):raise ValueError("invalid ASR language")
    audio_hash=sha256(audio)
    if duration(probe(audio),"audio")>MAX_SECONDS:raise ValueError("ASR duration exceeds budget")
    ready=readiness(root,manifest)
    if not ready["ready_to_attempt"]:raise ValueError(ready["reason"])
    signature=digest({"audio":audio_hash,"model":ready["model_signature"],"runtime":ready["runtime_version"],
                      "language":language,"engine":sha256(Path(__file__)),
                      "worker":sha256(Path(__file__).with_name("asr_worker.py")),
                      "decoder":sha256(Path(__file__).with_name("lyrics.py"))})
    with lock(cache):
        ck=Checkpoints(cache,signature,budget_seconds)
        ck.state["expected_artifacts"]=1;ck.save()
        def build(path):
            remaining=max(1,math.ceil(ck.deadline-time.monotonic())) if ck.deadline else None
            obj=json.loads(command([sys.executable,"-m","studio.asr_worker",audio,root,language,"--manifest",manifest],timeout=remaining))
            words,_=validate_transcript(obj,audio)
            if obj["audio_sha256"]!=audio_hash or sha256(audio)!=audio_hash or verify_model(root,manifest)!=ready["model_signature"]:
                raise ValueError("ASR inputs changed during inference")
            atomic_json(path,{"audio_sha256":audio_hash,"words":words,"source_format":"local-asr",
                              "model_signature":ready["model_signature"],"language":language})
        def validate(path):
            obj=read_json(path);words,_=validate_transcript(obj,audio)
            if obj.get("audio_sha256")!=audio_hash or obj.get("model_signature")!=ready["model_signature"]:
                raise ValueError("ASR checkpoint binding mismatch")
            return {"words":len(words)}
        try:path,_=ck.get("transcript.json",build,validate)
        except CommandTimeout as exc:
            ck.state.update(state="paused",active=None);ck.state.pop("error",None);ck.save()
            raise RenderPaused(str(exc)) from exc
        obj=read_json(path);validate(path)
        if sha256(audio)!=audio_hash:raise ValueError("ASR audio changed")
        ck.completed()
        return obj,{"signature":signature,"built":ck.built,"reused":ck.reused}
