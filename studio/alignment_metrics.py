"""Measured lexical error and boundary differences against a reference transcript."""
import numpy as np
from studio.hybrid_alignment import unique_mapping
from studio.lyrics import norm,validate_transcript

def evaluate(audio, reference, candidate):
    ref,_=validate_transcript(reference,audio)
    hyp,_=validate_transcript(candidate,audio)
    a,b=[norm(w["text"]) for w in ref],[norm(w["text"]) for w in hyp]
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):
            row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=row
    mapping,_=unique_mapping(a,b)
    errors=[abs(ref[i][edge]-hyp[j][edge]) for i,j in mapping.items() for edge in ("start","end")]
    return {"reference_words":len(a),"candidate_words":len(b),"edit_distance":prev[-1],"wer":prev[-1]/len(a),
            "unambiguous_matches":len(mapping),"matched_coverage":len(mapping)/len(a),
            "boundary_mae_seconds":float(np.mean(errors)) if errors else None,
            "boundary_p95_seconds":float(np.percentile(errors,95)) if errors else None,
            "within_150ms":sum(e<=.15 for e in errors)/len(errors) if errors else None,
            "reference_review_declared":reference.get("reviewed") is True,
            "scope":"comparison to supplied reference, not certification"}
