"""Bounded, deterministic CTC forced alignment on acoustic log probabilities."""
import math
import numpy as np
from studio.phoneme_lexicon import IPA, BLANK, DELIMITER

FRAME_SECONDS = .02
MAX_FRAMES = 30000
MAX_CELLS = 64_000_000
MIN_PHONE_POSTERIOR = .20
MIN_WORD_COVERAGE = .75
MAX_WORD_SECONDS = 5.0

def validate_scores(logp):
    if not isinstance(logp,np.ndarray) or logp.ndim!=2 or logp.shape[1]!=len(IPA) or not 1<=logp.shape[0]<=MAX_FRAMES:
        raise ValueError("invalid phonetic posterior shape")
    if logp.dtype.kind!="f" or not np.isfinite(logp).all() or np.max(logp)>1e-4:
        raise ValueError("phonetic posteriors must be finite log probabilities")
    if not np.allclose(np.logaddexp.reduce(logp,axis=1),0,atol=.002):
        raise ValueError("phonetic posteriors must be normalized")
    return np.ascontiguousarray(logp,dtype=np.float32)

def _states(words):
    if not words or any(not word for word in words):
        raise ValueError("empty phonetic sequence")
    states=[(BLANK,DELIMITER)]
    mapping=[]
    for wi, word in enumerate(words):
        for pi, ids in enumerate(word):
            if not ids or any(type(p) is not int or p<1 or p>=36 for p in ids):
                raise ValueError("invalid phonetic target")
            states.append(tuple(ids));mapping.append((wi,pi))
            states.append((BLANK,DELIMITER) if pi==len(word)-1 else (BLANK,))
    return states,mapping

def viterbi(logp, words):
    """Return absolute state path; repeated/shared phones require an intervening blank."""
    logp=validate_scores(logp)
    states,mapping=_states(words)
    frames, count=len(logp),len(states)
    if frames*count>MAX_CELLS:raise ValueError("phonetic alignment exceeds DP budget; divide lyrics/audio")
    if frames<len(mapping):raise ValueError("audio has fewer frames than target phones")
    width=max(map(len,states))
    ids=np.array([s+(s[0],)*(width-len(s)) for s in states],dtype=np.int32)
    skip=np.array([i>=3 and i%2==1 and not set(states[i]).intersection(states[i-2]) for i in range(count)])
    back=np.empty((frames,count),dtype=np.uint8)
    previous=np.full(count,-np.inf,dtype=np.float32);previous[0]=0
    transitions=np.empty((3,count),dtype=np.float32)
    for frame,row in enumerate(logp):
        transitions[0]=previous
        transitions[1,0]=-np.inf;transitions[1,1:]=previous[:-1]
        transitions[2,:2]=-np.inf;transitions[2,2:]=np.where(skip[2:],previous[:-2],-np.inf)
        move=transitions.argmax(axis=0)
        previous=transitions[move,np.arange(count)]+row[ids].max(axis=1)
        back[frame]=move
    end=count-1 if previous[-1]>=previous[-2] else count-2
    if not np.isfinite(previous[end]):raise ValueError("no monotone phonetic path")
    path=np.empty(frames,dtype=np.int32)
    for frame in range(frames-1,-1,-1):
        path[frame]=end
        end-=int(back[frame,end])
    if end!=0:raise ValueError("incomplete phonetic path")
    return path

def word_candidates(logp, words, *, duration):
    """Candidates only, with acoustic evidence; low-coverage words remain unmarked.

    Score is a heuristic, not calibrated probability of word correctness.
    """
    logp=validate_scores(logp)
    if not math.isfinite(duration) or duration<=0 or abs(len(logp)*FRAME_SECONDS-duration)>.1:
        raise ValueError("posterior clock differs from decoded audio")
    states,mapping=_states(words)
    path=viterbi(logp,words)
    # State sequence monotonic: locate each phone interval without repeated scans.
    ends=np.searchsorted(path,np.arange(1,len(states)+1),side="left")
    starts=np.r_[0,ends[:-1]]
    grouped=[[] for _ in words]
    for j,(wi,_) in enumerate(mapping):
        state=2*j+1
        start,end=int(starts[state]),int(ends[state])
        if end<=start:raise ValueError("missing phone on forced path")
        peak=float(np.exp(logp[start:end,list(states[state])].max()))
        grouped[wi].append((start,end,peak))
    result=[]
    for phones in grouped:
        start=phones[0][0]*FRAME_SECONDS
        end=min(duration,phones[-1][1]*FRAME_SECONDS)
        peaks=[p[2] for p in phones]
        coverage=sum(p>=MIN_PHONE_POSTERIOR for p in peaks)/len(peaks)
        score=sum(peaks)/len(peaks)
        # At least 75% of phones supported, including onset and offset.
        usable=(coverage>=MIN_WORD_COVERAGE and peaks[0]>=MIN_PHONE_POSTERIOR and
                peaks[-1]>=MIN_PHONE_POSTERIOR and end-start>=.01 and end-start<=MAX_WORD_SECONDS
                and score>=.30)
        result.append({"start":round(start,6) if usable else None,
                       "end":round(end,6) if usable else None,
                       "source":"phonetic" if usable else "unmarked",
                       "confidence":round(score,4),"phone_coverage":round(coverage,4),
                       "reason":None if usable else "insufficient_acoustic_evidence"})
    return result
