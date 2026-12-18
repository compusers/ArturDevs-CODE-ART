"""Audio-grounded lyric alignment; no synthetic karaoke timing or network requests."""
import difflib
import os
import json
import math
import re
import unicodedata
from pathlib import Path
from studio.contract import cues, sha256
from studio.media import duration,probe

MAX_WORDS=2500

def norm(text):
    text=unicodedata.normalize("NFKD",text.casefold())
    return "".join(c for c in text if c.isalnum() and not unicodedata.combining(c))

def validate_transcript(obj,audio):
    if not isinstance(obj,dict) or obj.get("audio_sha256")!=sha256(audio):
        raise ValueError("transcript must identify the exact audio SHA-256")
    words=obj.get("words");limit=duration(probe(audio),"audio")
    if not isinstance(words,list) or not 1<=len(words)<=MAX_WORDS:
        raise ValueError("invalid timed transcript length")
    result=[];previous_end=0
    for word in words:
        if not isinstance(word,dict):raise ValueError("invalid transcript word")
        s,e=word.get("start"),word.get("end");text=word.get("text")
        if (not isinstance(text,str) or len(text)>80 or not norm(text) or len(text.split())!=1
            or type(s) not in (int,float) or type(e) not in (int,float)
            or not math.isfinite(s) or not math.isfinite(e) or s<previous_end-.005 or s<0
            or e<=s or e>limit+.03):
            raise ValueError("transcript words require monotonic start/end on the audio clock")
        previous_end=max(previous_end,e);result.append({"start":float(s),"end":min(float(e),limit),"text":text.strip()})
    return result,limit

def local_transcript(audio,model_dir,language="es"):
    """Optional local ASR. No install/download: explicitly supplied model directory only."""
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_HUB_DISABLE_TELEMETRY="1")
    model_dir=Path(model_dir).resolve()
    if not model_dir.is_dir() or not (model_dir/"model.bin").is_file() or not (model_dir/"tokenizer.json").is_file():
        raise ValueError("complete local faster-whisper model directory required; no downloads")
    try:from faster_whisper import WhisperModel
    except ImportError as exc:raise ValueError("optional faster-whisper not installed; provide timed transcript") from exc
    model=WhisperModel(str(model_dir),device="cpu",compute_type="int8",cpu_threads=4,num_workers=1,local_files_only=True)
    master_hash=sha256(audio)
    segments,_=model.transcribe(str(audio),language=language,word_timestamps=True,condition_on_previous_text=False)
    items=[]
    for segment in segments:
        for word in segment.words or []:
            if not norm(word.word):continue
            items.append({"text":word.word.strip(),"start":word.start,"end":word.end})
            if len(items)>MAX_WORDS:raise ValueError("transcript exceeds word budget")
    if sha256(audio)!=master_hash:raise ValueError("audio changed during recognition")
    return {"audio_sha256":master_hash,"words":items}

def read_json(path):
    p=Path(path)
    if p.stat().st_size>2*1024*1024:raise ValueError("alignment input too large")
    return json.loads(p.read_text(encoding="utf-8"),parse_constant=lambda _:None)

def lyric_lines(path):
    """Canonical singable phrases; a standalone slash denotes a phrase break."""
    path=Path(path)
    if path.stat().st_size>128*1024:raise ValueError("lyrics input too large")
    lines=[part.split() for line in path.read_text(encoding="utf-8-sig").splitlines()
           for part in re.split(r"\s+/\s+",line.strip()) if part.strip()]
    if not 1<=sum(map(len,lines))<=MAX_WORDS:
        raise ValueError("invalid lyrics length")
    if any(len(tokens)>40 or len(" ".join(tokens))>250 or any(not norm(t) or len(t)>40 for t in tokens) for tokens in lines):
        raise ValueError("lyrics need one short singable phrase per line")
    return lines

def align(audio,lyrics,transcript):
    """Monotone sequence matching with authentic observed word starts.
    Unmatched lines are intentionally omitted, not interpolated. Repeats are
    aligned in their sequence context, but ambiguous singing still needs review."""
    tokens_by_line=lyric_lines(lyrics);lines=[" ".join(tokens) for tokens in tokens_by_line]
    flat=[];ranges=[]
    for tokens in tokens_by_line:
        a=len(flat);flat+=tokens;ranges.append((a,len(flat)))
    words,limit=validate_transcript(transcript,audio)
    matcher=difflib.SequenceMatcher(None,[norm(t) for t in flat],[norm(w["text"]) for w in words],autojunk=False)
    mapping={a+i:b+i for a,b,n in matcher.get_matching_blocks() for i in range(n)}
    result=[];unresolved=[];prev=0
    for line,(a,b) in zip(lines,ranges):
        ix=[mapping.get(i) for i in range(a,b)]
        if any(i is None for i in ix) or any(y!=x+1 for x,y in zip(ix,ix[1:])):
            unresolved.append({"line":len(result)+len(unresolved)+1,"text":line,"reason":"unmatched_or_noncontiguous"});continue
        observed=[words[i] for i in ix]
        start=observed[0]["start"];end=observed[-1]["end"]
        if start<prev or end-start<.04 or any(y["start"]-x["end"]>3 for x,y in zip(observed,observed[1:])) or any(y["start"]-x["start"]<.01 for x,y in zip(observed,observed[1:])):
            unresolved.append({"line":len(result)+len(unresolved)+1,"text":line,"reason":"timing_ambiguous"});continue
        boundaries=all(x["end"]-x["start"]>=.01-1e-9 and (j==len(observed)-1 or x["end"]<=observed[j+1]["start"]) for j,x in enumerate(observed))
        result.append({"start":start,"end":end,"text":" ".join(flat[a:b]),
                       "words":[{"time":w["start"],"text":t,**({"end":w["end"]} if boundaries else {})} for w,t in zip(observed,flat[a:b])]})
        prev=end
    return {"schema":1,"audio_sha256":sha256(audio),"lyrics_sha256":sha256(lyrics),"audio_duration":limit,
            "method":"monotone-observed-word-matching","review_required":True,"total_lines":len(lines),
            "matched_words":len(mapping),"total_words":len(flat),"unresolved":unresolved,
            "cues":cues(result,limit)}

def approved_cues(path,audio,end,allow_partial=False):
    obj=read_json(path)
    if not isinstance(obj,dict) or obj.get("schema")!=1 or obj.get("audio_sha256")!=sha256(audio):
        raise ValueError("alignment does not belong to the master audio")
    if not allow_partial and obj.get("unresolved")!=[]:raise ValueError("unresolved lyric lines; review/correct alignment")
    if not obj.get("cues"):raise ValueError("no timed lyric cues")
    return cues(obj["cues"],end)
