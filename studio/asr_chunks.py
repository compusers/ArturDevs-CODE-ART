"""Sample-clock ASR with independent validated checkpoints and boundary ownership."""
import json
import math
import sys
import tempfile
import time
from pathlib import Path
from studio.asr_backend import readiness, verify_model
from studio.audio_focus import RATE, decode, write_wave
from studio.checkpoint import Checkpoints, atomic_json, digest, lock
from studio.contract import sha256
from studio.execution import command, CommandTimeout, RenderPaused, emit
from studio.lyrics import MAX_WORDS, norm, read_json, validate_transcript

def windows(samples, seconds):
    if type(seconds) is not int or not 10 <= seconds <= 60:
        raise ValueError("ASR chunk duration must be 10–60 seconds")
    step, context = seconds*RATE, RATE
    return [(a, min(samples,a+step), max(0,a-context), min(samples,a+step+context))
            for a in range(0,samples,step)]

def owned(words, window):
    a,b,x,y = window
    result = []
    for w in words:
        start, end = w["start"]+x/RATE, w["end"]+x/RATE
        if a/RATE <= (start+end)/2 < b/RATE and end <= y/RATE:
            result.append({"text":w["text"],"start":start,"end":end})
    return result

def merge(parts):
    """Drop both overlapping candidates instead of inventing a boundary."""
    words = sorted((w for part in parts for w in part),key=lambda w:(w["start"],w["end"]))
    collided = set()
    widest = None
    for i,w in enumerate(words):
        if widest is not None and w["start"] < words[widest]["end"]:
            collided.update((i,widest))
        if widest is None or w["end"] > words[widest]["end"]:
            widest = i
    return [w for i,w in enumerate(words) if i not in collided],len(collided)

def build_chunk(pcm, window, root, manifest, language, timeout):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/"chunk.wav"
        write_wave(path,pcm[window[2]:window[3]])
        obj = json.loads(command([sys.executable,"-m","studio.asr_worker",path,root,language,
                                  "--manifest",manifest],timeout=timeout))
        if obj.get("audio_sha256") != sha256(path):
            raise ValueError("ASR chunk audio mismatch")
        words = obj.get("words")
        if words == []:
            return []
        words,_ = validate_transcript(obj,path)
        return owned(words,window)

def verify_chunk(obj, window, signature):
    if obj.get("signature") != signature or obj.get("window") != list(window):
        raise ValueError("ASR chunk binding mismatch")
    words = obj.get("words")
    if not isinstance(words,list) or len(words)>MAX_WORDS:
        raise ValueError("invalid ASR chunk words")
    a,b,x,y=window
    prev=x/RATE
    for w in words:
        s,e=w["start"],w["end"]
        if (not math.isfinite(s) or not math.isfinite(e) or s<prev-.005 or e<=s or e>y/RATE
                or not a/RATE <= (s+e)/2 < b/RATE or not isinstance(w["text"],str) or not norm(w["text"])):
            raise ValueError("invalid ASR chunk timing")
        prev=max(prev,e)
    return {"words":len(words)}

def transcribe_blocks(audio,root,manifest,cache,language="es",budget_seconds=None,seconds=30,focus=False):
    import re
    if not re.fullmatch(r"[a-z]{2,3}",language) or (budget_seconds is not None and not 1<=budget_seconds<=3600):
        raise ValueError("invalid ASR language or budget")
    ready=readiness(root,manifest)
    if not ready["ready_to_attempt"]:
        raise ValueError(ready["reason"])
    master=sha256(audio)
    pcm=decode(audio,focus)
    ranges=windows(len(pcm),seconds)
    engine={n:sha256(Path(__file__).with_name(n)) for n in ("asr_chunks.py","asr_backend.py","asr_worker.py","audio_focus.py","lyrics.py")}
    key=digest({"master":master,"model":ready["model_signature"],"runtime":ready["runtime_version"],"language":language,
                "engine":engine,"pcm":__import__("hashlib").sha256(pcm.tobytes()).hexdigest(),"ranges":ranges,"focus":focus})
    with lock(cache):
        ck=Checkpoints(cache,key,budget_seconds)
        ck.state["expected_artifacts"]=len(ranges);ck.save()
        parts=[]
        for i,window in enumerate(ranges):
            def build(path):
                timeout=max(1,math.ceil(ck.deadline-time.monotonic())) if ck.deadline else None
                words=build_chunk(pcm,window,root,manifest,language,timeout)
                atomic_json(path,{"signature":key,"window":list(window),"words":words})
            try:
                path,_=ck.get(f"asr-{i:03}.json",build,lambda p:verify_chunk(read_json(p),window,key))
            except CommandTimeout as exc:
                ck.state.update(state="paused",active=None);ck.state.pop("error",None);ck.save()
                raise RenderPaused("ASR paused; verified blocks retained") from exc
            obj=read_json(path);verify_chunk(obj,window,key);parts.append(obj["words"])
            emit("asr_progress",completed=i+1,total=len(ranges),reused=ck.reused)
        if sha256(audio)!=master or verify_model(root,manifest)!=ready["model_signature"]:
            raise ValueError("ASR inputs changed during inference")
        words,conflicts=merge(parts)
        obj={"audio_sha256":master,"words":words,"source_format":"local-asr-chunked","model_signature":ready["model_signature"],
             "language":language,"voice_focus":focus,"boundary_conflicts":conflicts,"review_required":True}
        validate_transcript(obj,audio)
        ck.completed()
        return obj,{"signature":key,"built":ck.built,"reused":ck.reused,"blocks":len(ranges)}
