"""Audio-to-phoneme chunks, verified resume, then monotone lyric alignment."""
import subprocess
from pathlib import Path
import numpy as np
from studio.contract import MAX_SECONDS,sha256
from studio.checkpoint import Checkpoints,digest,lock
from studio.execution import emit
from studio.media import LOCAL_INPUT,probe,duration
from studio.karaoke import make_draft
from studio.phoneme_lexicon import encode_words,IPA
from studio.phonetic_ctc import word_candidates,validate_scores
from studio.phonetic_model import (MODEL_ID,MODEL_REVISION,WEIGHTS_SHA256,SAMPLE_RATE,
    FRAME_STRIDE,RECEPTIVE_FIELD,WINDOW_SECONDS,CONTEXT_SECONDS,LocalAcousticModel,
    verify_weights,runtime_versions,readiness)

def decode_pcm(audio):
    limit=duration(probe(audio),"audio")
    if limit>MAX_SECONDS:raise ValueError("audio exceeds Studio duration budget")
    # Child inherits the bounded worker process group; no remote protocol.
    args=["ffmpeg","-nostdin","-v","error",*LOCAL_INPUT,"-i",str(Path(audio).resolve()),
          "-map","0:a:0","-vn","-t",str(MAX_SECONDS+.1),"-ac","1","-ar",str(SAMPLE_RATE),
          "-f","f32le","pipe:1"]
    raw=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                       timeout=90,check=False)
    if raw.returncode:raise ValueError("local audio decode failed")
    pcm=np.frombuffer(raw.stdout,dtype="<f4")
    if not RECEPTIVE_FIELD<=len(pcm)<=MAX_SECONDS*SAMPLE_RATE or not np.isfinite(pcm).all():
        raise ValueError("invalid acoustic PCM sample count")
    if abs(len(pcm)/SAMPLE_RATE-limit)>.1:raise ValueError("decoded audio and master duration differ")
    return pcm

def chunks(samples):
    """Every output is on one global 320-sample grid; overlapping context is discarded."""
    total=(samples-RECEPTIVE_FIELD)//FRAME_STRIDE+1
    stride=WINDOW_SECONDS*SAMPLE_RATE//FRAME_STRIDE
    context=CONTEXT_SECONDS*SAMPLE_RATE//FRAME_STRIDE
    for first in range(0,total,stride):
        last=min(total,first+stride)
        offset=max(0,first-context)
        stop=min(samples,(last+context-1)*FRAME_STRIDE+RECEPTIVE_FIELD)
        yield first,last,offset,stop

def _load_scores(path,rows):
    if path.stat().st_size>rows*len(IPA)*4+1024:
        raise ValueError("oversized phonetic chunk")
    scores=np.load(path,allow_pickle=False,mmap_mode="r",max_header_size=1024)
    if scores.shape!=(rows,len(IPA)) or scores.dtype!=np.float32:
        raise ValueError("phonetic chunk has incorrect dimensions")
    return validate_scores(scores)

def acoustic_scores(pcm, cache, signature, factory, budget_seconds=None):
    """Factory lazily loads model; resume needs no model invocation for verified chunks."""
    pieces=list(chunks(len(pcm)))
    arrays=[];model=None
    with lock(cache):
        cp=Checkpoints(cache,signature,budget_seconds)
        cp.state["expected_artifacts"]=len(pieces);cp.save()
        for i,(first,last,offset,stop) in enumerate(pieces):
            rows=last-first
            def build(path):
                nonlocal model
                if model is None:model=factory()
                values=validate_scores(model(pcm[offset*FRAME_STRIDE:stop]))
                selected=values[first-offset:last-offset]
                if selected.shape!=(rows,len(IPA)):raise ValueError("phonetic chunk clock mismatch")
                with path.open("wb") as f:np.save(f,selected.astype(np.float32),allow_pickle=False)
            def validate(path):
                _load_scores(path,rows)
                return {"first_frame":first,"last_frame":last,"rows":rows}
            path,_=cp.get(f"phoneme-{i:04d}.npy",build,validate)
            arrays.append(_load_scores(path,rows))
            emit("phonetic_progress",completed=i+1,total=len(pieces),reused=cp.reused)
        result=np.concatenate(arrays)
        cp.completed()
        return result,{"chunks":len(pieces),"reused":cp.reused,"built":cp.built,"signature":signature}

def candidates_to_draft(draft, scores, pronunciation, provenance):
    """Preserve canonical spelling; acoustic candidates can only become final after listening review."""
    candidates=word_candidates(scores,pronunciation,duration=draft["audio_duration"])
    words=[w for line in draft["lines"] for w in line["words"]]
    if len(words)!=len(candidates):raise ValueError("phonetic and lyric word counts differ")
    for word,candidate in zip(words,candidates):word.update(candidate)
    draft["phonetic_matches"]=sum(w["source"]=="phonetic" for w in words)
    draft["phonetic_alignment"]={**provenance,"review_required":True,
                                 "score_is_calibrated":False,"frame_seconds":.02}
    return draft

def preflight_local(audio,lyrics,overrides=None,model_dir=None):
    draft=make_draft(audio,lyrics)
    words=[w["text"] for line in draft["lines"] for w in line["words"]]
    pronunciation=encode_words(words,overrides)
    pcm=decode_pcm(audio)
    if sha256(audio)!=draft["audio_sha256"] or sha256(lyrics)!=draft["lyrics_sha256"]:
        raise ValueError("preflight inputs changed during decode")
    return {"audio_sha256":draft["audio_sha256"],"duration":draft["audio_duration"],
            "decoded_seconds":len(pcm)/SAMPLE_RATE,"words":len(words),
            "phrases":len(draft["lines"]),"phones":sum(map(len,pronunciation)),
            "expected_chunks":len(list(chunks(len(pcm)))),"phonetic_model":readiness(model_dir),
            "alignment_performed":False}

def align_local(audio,lyrics,model_dir,cache,overrides=None,threads=4,budget_seconds=None):
    draft=make_draft(audio,lyrics)
    words=[w["text"] for line in draft["lines"] for w in line["words"]]
    pronunciation=encode_words(words,overrides)
    root=verify_weights(model_dir)
    versions=runtime_versions()
    if not all(versions.values()):raise ValueError("local phonetic dependencies unavailable; no downloads performed")
    pcm=decode_pcm(audio)
    if sha256(audio)!=draft["audio_sha256"]:raise ValueError("master changed during decode")
    # Every dependency that can change posterior bytes enters the cache key.
    from studio.media import run
    signature=digest({"audio":draft["audio_sha256"],"model":WEIGHTS_SHA256,"versions":versions,
        "ffmpeg":run(["ffmpeg","-version"]).decode(), "threads":threads,
        "engine":sha256(Path(__file__)), "loader":sha256(Path(__file__).with_name("phonetic_model.py")),
        "window":WINDOW_SECONDS,"context":CONTEXT_SECONDS,"samples":len(pcm)})
    scores,stats=acoustic_scores(pcm,cache,signature,lambda:LocalAcousticModel(root,threads),budget_seconds)
    if sha256(audio)!=draft["audio_sha256"] or sha256(lyrics)!=draft["lyrics_sha256"]:
        raise ValueError("alignment inputs changed during inference")
    return candidates_to_draft(draft,scores,pronunciation,{
        "model":MODEL_ID,"model_revision":MODEL_REVISION,"weights_sha256":WEIGHTS_SHA256,
        "language":"es-MX","method":"ctc-forced-alignment","cache":stats})
