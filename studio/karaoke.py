"""Private word-level karaoke drafts, reviewed timing and provider-neutral import."""
import difflib
import math
from pathlib import Path
from studio.contract import MAX_SECONDS, cues, sha256
from studio.lyrics import MAX_WORDS, norm, lyric_lines, validate_transcript
from studio.media import duration, probe

def import_words(audio, raw, source_format, confirmed=False):
    """Bind supplied observed timings; unbound provider files need explicit provenance confirmation."""
    if not isinstance(raw,dict):raise ValueError("transcript JSON object required")
    digest=sha256(audio)
    bound=raw.get("audio_sha256")
    if bound is not None and bound!=digest:raise ValueError("transcript belongs to another audio")
    if bound is None and not confirmed:raise ValueError("confirm transcript was generated from this exact audio")
    if source_format=="whisperx":
        words=raw.get("words") or [w for segment in raw.get("segments",[]) for w in segment.get("words",[])]
    elif source_format in ("scribe","generic"):words=raw.get("words")
    else:raise ValueError("unsupported timed transcript format")
    if not isinstance(words,list) or not 1<=len(words)<=MAX_WORDS*5:raise ValueError("invalid provider words")
    result=[];omitted=0
    for word in words:
        if not isinstance(word,dict):raise ValueError("invalid provider word")
        if word.get("type") in ("spacing","audio_event"):continue
        if word.get("start") is None or word.get("end") is None:
            omitted+=1;continue
        text=word.get("text",word.get("word"))
        if not isinstance(text,str):raise ValueError("word text required")
        if not norm(text):continue
        result.append({"text":text.strip(),"start":word["start"],"end":word["end"]})
    obj={"audio_sha256":digest,"words":result}
    validated,_=validate_transcript(obj,audio)
    return {"audio_sha256":digest,"source_format":source_format,
            "source_binding":"provided_hash" if bound else "operator_confirmed",
            "omitted_untimed_tokens":omitted,"words":validated}

def make_draft(audio,lyrics,transcript=None):
    lines=lyric_lines(lyrics)
    limit=duration(probe(audio),"audio")
    if not 0<limit<=MAX_SECONDS:raise ValueError("karaoke limited to project duration")
    flat=[w for line in lines for w in line];mapping={};observed=[]
    if transcript is not None:
        observed,_=validate_transcript(transcript,audio)
        matcher=difflib.SequenceMatcher(None,[norm(w) for w in flat],[norm(w["text"]) for w in observed],autojunk=False)
        mapping={a+i:b+i for a,b,n in matcher.get_matching_blocks() for i in range(n)}
    result=[];cursor=0
    for tokens in lines:
        words=[]
        for word in tokens:
            match=observed[mapping[cursor]] if cursor in mapping else None
            words.append({"text":word,"start":match["start"] if match else None,
                          "end":match["end"] if match else None,"source":"observed" if match else "unmarked"})
            cursor+=1
        result.append({"reviewed":False,"words":words})
    return {"schema":1,"kind":"studio-karaoke-draft","audio_sha256":sha256(audio),
            "lyrics_sha256":sha256(lyrics),"audio_duration":limit,"lines":result,
            "observed_matches":len(mapping),"total_words":len(flat)}

def _finite(value,limit):
    return type(value) in (int,float) and math.isfinite(value) and 0<=value<=limit

def finalize(audio,lyrics,draft,allow_partial=False):
    """Validate canonical text, provenance and individually reviewed phrases. Never invent timing."""
    lines=lyric_lines(lyrics); limit=duration(probe(audio),"audio")
    if not isinstance(draft,dict) or draft.get("schema")!=1 or draft.get("kind")!="studio-karaoke-draft":
        raise ValueError("invalid karaoke draft")
    if draft.get("audio_sha256")!=sha256(audio) or draft.get("lyrics_sha256")!=sha256(lyrics):
        raise ValueError("karaoke draft belongs to different audio or lyrics")
    if not isinstance(draft.get("lines"),list) or len(draft["lines"])!=len(lines):
        raise ValueError("draft lyric structure mismatch")
    result=[];unresolved=[];previous=0;marked=0;phonetic_reviewed=0
    for n,(canonical,line) in enumerate(zip(lines,draft["lines"]),1):
        if not isinstance(line,dict) or not isinstance(line.get("words"),list) or type(line.get("reviewed")) is not bool:
            raise ValueError("invalid draft phrase")
        words=line["words"]
        if len(words)!=len(canonical) or any(not isinstance(w,dict) or w.get("text")!=t for w,t in zip(words,canonical)):
            raise ValueError("draft text differs from canonical lyrics")
        reason=None;cursor=previous
        for w in words:
            s,e=w.get("start"),w.get("end")
            if not _finite(s,limit) or not _finite(e,limit) or e-s<.01-1e-9 or s<cursor:
                reason="missing_or_overlapping_word_timing";break
            if w.get("source") not in ("observed","manual","phonetic"):
                reason="unverified_word_provenance";break
            if w.get("source")=="phonetic":
                from studio.phonetic_model import MODEL_ID,MODEL_REVISION,WEIGHTS_SHA256
                meta=draft.get("phonetic_alignment")
                if (not isinstance(meta,dict) or meta.get("weights_sha256")!=WEIGHTS_SHA256
                    or meta.get("model")!=MODEL_ID or meta.get("model_revision")!=MODEL_REVISION
                    or not _finite(w.get("confidence"),1) or not _finite(w.get("phone_coverage"),1)
                    or w["confidence"]<.30 or w["phone_coverage"]<.75):
                    reason="invalid_phonetic_provenance";break
            cursor=e
        if not reason and not line["reviewed"]:reason="phrase_not_reviewed"
        if reason:
            unresolved.append({"line":n,"text":" ".join(canonical),"reason":reason})
            continue
        result.append({"start":words[0]["start"],"end":words[-1]["end"],"text":" ".join(canonical),
                       "words":[{"time":w["start"],"end":w["end"],"text":w["text"]} for w in words]})
        previous=words[-1]["end"];marked+=len(words);phonetic_reviewed+=sum(w["source"]=="phonetic" for w in words)
    if unresolved and not allow_partial:raise ValueError(f"{len(unresolved)} phrases need timing/review; no full alignment exported")
    if not result:raise ValueError("no reviewed complete phrases")
    return {"schema":1,"audio_sha256":sha256(audio),"lyrics_sha256":sha256(lyrics),"audio_duration":limit,
            "method":"reviewed-phonetic-word-boundaries" if phonetic_reviewed else "reviewed-observed-word-boundaries","review_required":True,
            "reviewed_phonetic_words":phonetic_reviewed,
            "total_lines":len(lines),"matched_words":marked,"total_words":sum(map(len,lines)),
            "unresolved":unresolved,"cues":cues(result,limit)}

def editor_html(audio,lyrics,draft,output):
    """Embed only private lyrics and alignment data; audio selected locally and checked by SHA."""
    import json
    output=Path(output)
    if output.exists():raise ValueError("editor output exists")
    if draft.get("audio_sha256")!=sha256(audio) or draft.get("lyrics_sha256")!=sha256(lyrics):
        raise ValueError("editor draft belongs to different inputs")
    expected=make_draft(audio,lyrics)
    if draft.get("schema")!=1 or draft.get("kind")!=expected["kind"] or not isinstance(draft.get("lines"),list) or len(draft["lines"])!=len(expected["lines"]):
        raise ValueError("invalid editor draft")
    for line,base_line in zip(draft["lines"],expected["lines"]):
        if not isinstance(line,dict) or type(line.get("reviewed")) is not bool or not isinstance(line.get("words"),list) or any(not isinstance(w,dict) for w in line["words"]) or [w.get("text") for w in line["words"]]!=[w["text"] for w in base_line["words"]]:
            raise ValueError("editor draft text differs from canonical lyrics")
    if "acoustic_guide" in draft:
        from studio.acoustic_guide import validate_guide
        validate_guide(draft["acoustic_guide"],expected["audio_sha256"],expected["audio_duration"])
    draft={**draft,"total_words":expected["total_words"],"audio_duration":expected["audio_duration"]}
    clean=json.dumps(draft,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    base=Path(__file__).parent/"web"
    html=(base/"karaoke-editor.html").read_text(encoding="utf-8")
    html=html.replace("{{DRAFT_JSON}}",clean).replace("{{EDITOR_JS}}",(base/"karaoke-editor.js").read_text(encoding="utf-8"))
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(html,encoding="utf-8")
