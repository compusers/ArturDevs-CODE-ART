"""Conservative alignment of a canonical script to genuine timed observations."""
from bisect import bisect_left
import numpy as np
from studio.lyrics import norm, validate_transcript, MAX_WORDS

MAX_CELLS = (MAX_WORDS + 1) ** 2
CROSSCHECK_SECONDS = .15
ONSET_WINDOW = .08


def lcs_matrix(a, b):
    """Prefix LCS lengths, bounded 16-bit rows; no substitution of different words."""
    if (len(a)+1)*(len(b)+1)>MAX_CELLS:
        raise ValueError("hybrid alignment exceeds cell budget")
    matrix=np.zeros((len(a)+1,len(b)+1),dtype=np.uint16)
    target=np.asarray(b,dtype=object)
    for i,token in enumerate(a):
        prior=matrix[i]
        matched=np.where(target==token,prior[:-1]+1,0)
        matrix[i+1,1:]=np.maximum.accumulate(np.maximum(prior[1:],matched))
    return matrix


def unique_mapping(canonical, transcript):
    """Only match words forced to the same observation in every optimal LCS.

    Repeated choruses with omissions can have multiple equivalent paths.
    Mark such words as uncertain instead of assigning an arbitrary repeat.
    """
    a=[norm(t) for t in canonical];b=[norm(t) for t in transcript]
    if not a or not b:return {},{i:"unmatched" for i in range(len(a))}
    prefix=lcs_matrix(a,b);suffix=lcs_matrix(a[::-1],b[::-1])[::-1,::-1]
    optimum=int(prefix[-1,-1]);target=np.asarray(b,dtype=object)
    mapping={};unresolved={}
    for i,token in enumerate(a):
        candidates=np.flatnonzero((target==token)&(prefix[i,:-1]+1+suffix[i+1,1:]==optimum))
        skip_possible=bool(np.any(prefix[i,:]+suffix[i+1,:]==optimum))
        if len(candidates)==1 and not skip_possible:mapping[i]=int(candidates[0])
        else:unresolved[i]="ambiguous_repeat_or_omission" if len(candidates) else "unmatched"
    return mapping,unresolved


def nearest_onset(events,time):
    """An advisory nearby signal event; never a replacement word timestamp."""
    if not events:return None
    i=bisect_left(events,time);options=events[max(0,i-1):min(len(events),i+1)]
    t=min(options,key=lambda v:(abs(v-time),v))
    if abs(t-time)>ONSET_WINDOW+1e-9:return None
    return {"time":t,"offset_seconds":round(t-time,3),"advisory_only":True}


def _interval(w,limit):
    start,end=w.get("start"),w.get("end")
    return (type(start) in (int,float) and type(end) in (int,float)
            and 0<=start<end<=limit and end-start>=.01-1e-9)


def combine(draft,audio,transcript,guide,phonetic=False):
    """Merge observed word candidates and optional CTC; never approve a phrase."""
    words=[w for line in draft["lines"] for w in line["words"]]
    observed=[]
    if transcript is not None:observed,_=validate_transcript(transcript,audio)
    mapping,reasons=unique_mapping([w["text"] for w in words],[w["text"] for w in observed])
    events=[float(x["time"]) for x in guide["events"]]
    limit=draft["audio_duration"]
    counts={"observed":0,"phonetic":0,"agreement":0,"conflict":0,"ambiguous":0,"unmarked":0,"acoustic_advisories":0}
    previous=0
    for i,w in enumerate(words):
        ctc={k:w.get(k) for k in ("start","end","source","confidence","phone_coverage")} if phonetic and w.get("source")=="phonetic" and _interval(w,limit) else None
        obs=observed[mapping[i]] if i in mapping else None
        candidate=None;reason=reasons.get(i,"unmatched")
        w.update(start=None,end=None,source="unmarked")
        for k in ("confidence","phone_coverage","reason","hybrid_evidence","acoustic_advisory"):w.pop(k,None)
        evidence={}
        if obs and not _interval(obs,limit):obs=None;reason="invalid_observed_interval"
        if obs:evidence["observed"]={"index":mapping[i],"start":obs["start"],"end":obs["end"]}
        if ctc:evidence["phonetic"]={k:ctc[k] for k in ("start","end","confidence","phone_coverage")}
        if obs and ctc:
            if max(abs(obs[k]-ctc[k]) for k in ("start","end"))<=CROSSCHECK_SECONDS:
                evidence["status"]="agreement";counts["agreement"]+=1
                candidate={"start":obs["start"],"end":obs["end"],"source":"observed"}
            else:
                reason="backend_timing_conflict";counts["conflict"]+=1
        elif obs:candidate={"start":obs["start"],"end":obs["end"],"source":"observed"}
        elif ctc:candidate=ctc
        if candidate and candidate["start"]<previous:
            reason="candidate_clock_overlap";candidate=None
        if candidate:
            w.update(candidate);previous=candidate["end"];counts[candidate["source"]]+=1
            advice=nearest_onset(events,candidate["start"])
            if advice:w["acoustic_advisory"]=advice;counts["acoustic_advisories"]+=1
        else:
            w["reason"]=reason;counts["unmarked"]+=1
            if reason=="ambiguous_repeat_or_omission":counts["ambiguous"]+=1
        if evidence:w["hybrid_evidence"]=evidence
    for line in draft["lines"]:line["reviewed"]=False
    draft["observed_matches"]=counts["observed"]
    draft["phonetic_matches"]=counts["phonetic"]
    draft["hybrid_alignment"]={"method":"unique-monotone-lcs-and-ctc-crosscheck","review_required":True,
                               "observed_word_count":len(observed),"counts":counts,
                               "onset_advisory_seconds":ONSET_WINDOW,"crosscheck_seconds":CROSSCHECK_SECONDS}
    return draft
