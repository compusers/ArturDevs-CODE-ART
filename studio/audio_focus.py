"""Non-destructive local voice-band/center analysis, not source separation."""
import math
import tempfile
import wave
from pathlib import Path
import numpy as np
from studio.contract import MAX_SECONDS, sha256
from studio.media import LOCAL_INPUT, duration, probe, run, stream

RATE = 16000

def decode(audio, focus=False):
    meta = probe(audio)
    length = duration(meta, "audio")
    if length > MAX_SECONDS:
        raise ValueError("audio exceeds analysis budget")
    # Mono downmix retains in-phase center energy; band filter reduces rumble
    # and high-frequency content. Phase-opposed voices may be suppressed.
    filters = ["highpass=f=100", "lowpass=f=3800"] if focus else []
    args = ["ffmpeg", "-nostdin", "-v", "error", *LOCAL_INPUT, "-i", audio,
            "-map", "0:a:0", "-vn", "-ac", "1", "-ar", str(RATE)]
    if filters:
        args += ["-af", ",".join(filters)]
    raw = run([*args, "-t", str(MAX_SECONDS+.1), "-f", "s16le", "pipe:1"], timeout=120)
    pcm = np.frombuffer(raw, dtype="<i2")
    if not 400 <= len(pcm) <= RATE*MAX_SECONDS or abs(len(pcm)/RATE-length) > .1:
        raise ValueError("analysis PCM clock mismatch")
    return pcm

def write_wave(path, pcm):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(pcm.astype("<i2", copy=False).tobytes())

def rms_dbfs(pcm):
    v = pcm.astype(np.float64)/32768
    return round(20*math.log10(max(1e-5, float(np.sqrt(np.mean(v*v))))), 2)

def prepare(audio, output):
    output = Path(output)
    if output.suffix.lower() != ".wav" or output.exists():
        raise ValueError("voice analysis output must be a new WAV")
    original = sha256(audio)
    plain, focused = decode(audio), decode(audio, True)
    if len(plain) != len(focused) or sha256(audio) != original:
        raise ValueError("audio analysis clock or input changed")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        path = Path(folder)/"focus.wav"
        write_wave(path, focused)
        path.rename(output)
    return {"audio_sha256": original, "analysis_sha256": sha256(output),
            "samples": len(focused), "sample_rate": RATE, "seconds": len(focused)/RATE,
            "raw_dbfs": rms_dbfs(plain), "focused_dbfs": rms_dbfs(focused),
            "method": "mono-center-voice-band-100-3800Hz",
            "neural_separation": False, "word_alignment": False, "master_preserved": True}
