"""Bounded local diagnostic analysis: candidate onsets, silence, scene changes."""
import re
from pathlib import Path
import numpy as np
from studio.media import run, probe, stream, duration, LOCAL_INPUT
from studio.contract import sha256

def rhythm(path):
    if duration(probe(path),"audio") > 600:
        raise ValueError("analysis limited to 600 seconds")
    pcm=run(["ffmpeg","-nostdin","-loglevel","error",*LOCAL_INPUT,"-i",str(path),"-map","0:a:0","-ac","1","-ar","16000","-f","f32le","-"])
    signal=np.frombuffer(pcm,dtype="<f4")
    hop=320; win=640
    if len(signal)<win: return {"onset_candidates":[],"tempo_candidates":[]}
    windows=np.lib.stride_tricks.sliding_window_view(signal,win)[::hop]
    # Energy novelty, not a beat tracker; rhythmic and vocal onsets are candidates.
    energy=np.sqrt(np.mean(windows**2,axis=1))
    novelty=np.maximum(0,np.diff(energy,prepend=energy[0]))
    threshold=max(.006,float(np.median(novelty)+3*np.median(np.abs(novelty-np.median(novelty)))))
    selected=[]
    for i in range(1,len(novelty)-1):
        if novelty[i]>=threshold and novelty[i]>=novelty[i-1] and novelty[i]>novelty[i+1]:
            t=round(i*hop/16000,3)
            if not selected or t-selected[-1]>=.18: selected.append(t)
    tempos=[]
    # Correlation is advisory; harmonics can propose half/double tempo.
    if len(selected)>=4 and len(novelty)>=250:
        z=novelty-novelty.mean()
        n=1<<(2*len(z)-1).bit_length()
        corr=np.fft.irfft(np.abs(np.fft.rfft(z,n))**2,n)[:len(z)]
        if corr[0]>1e-8:
            for lag in range(17,min(51,len(corr)-1)):
                score=float(corr[lag]/corr[0])
                if score>.12 and corr[lag]>=corr[lag-1] and corr[lag]>corr[lag+1]:
                    tempos.append({"bpm":round(60/(lag*hop/16000),1),"correlation":round(score,3)})
    return {"onset_candidates":selected,"tempo_candidates":sorted(tempos,key=lambda x:x["correlation"],reverse=True)[:3]}

def onsets(path):
    return rhythm(path)["onset_candidates"]

def diagnostics(path):
    path=Path(path).resolve(); meta=probe(path)
    result={"file":path.name,"sha256":sha256(path),"duration":float(meta["format"]["duration"])}
    if not 0<result["duration"]<=600: raise ValueError("analysis limited to 600 seconds")
    if stream(meta,"audio"):
        result.update(rhythm(path))
        # silencedetect writes diagnostic messages to stderr; run explicitly.
        import subprocess
        p=subprocess.run(["ffmpeg","-nostdin","-hide_banner",*LOCAL_INPUT,"-i",str(path),"-vn","-af","silencedetect=n=-35dB:d=0.5","-f","null","-"],capture_output=True,timeout=600,check=True)
        lines=p.stderr.decode(errors="replace")
        result["silence_starts"]=[float(x) for x in re.findall(r"silence_start: ([\d.]+)",lines)]
        result["silence_ends"]=[float(x) for x in re.findall(r"silence_end: ([\d.]+)",lines)]
    if stream(meta,"video"):
        import subprocess
        p=subprocess.run(["ffmpeg","-nostdin","-hide_banner",*LOCAL_INPUT,"-i",str(path),"-an","-vf","scale=320:-2,select=gt(scene\\,0.35),showinfo","-f","null","-"],capture_output=True,timeout=600,check=True)
        result["scene_candidates"]=[float(x) for x in re.findall(r"pts_time:([\d.]+)",p.stderr.decode(errors="replace"))]
    result["review_required"]=True
    return result
