"""Measured local acoustic navigation guide; never a word or phoneme alignment."""
import math
from pathlib import Path
import numpy as np

from studio.checkpoint import Checkpoints, atomic_json, digest, lock
from studio.contract import MAX_SECONDS, sha256
from studio.execution import emit
from studio.lyrics import read_json
from studio.media import run
from studio.phonetic_pipeline import decode_pcm

RATE = 16000
HOP = 320
WINDOW = 640
MAX_EVENTS = MAX_SECONDS * 10
METHOD = "multiband-spectral-flux-v1"


def measure(pcm):
    """A 20 ms grid and 40 ms centered Hann window; process FFT batches."""
    pcm = np.asarray(pcm, dtype=np.float32)
    if pcm.ndim != 1 or not 400 <= len(pcm) <= RATE * MAX_SECONDS or not np.isfinite(pcm).all():
        raise ValueError("invalid PCM for acoustic guide")
    frame_count = (len(pcm) + HOP - 1) // HOP
    padded = np.pad(pcm, (WINDOW // 2, WINDOW))
    windows = np.lib.stride_tricks.sliding_window_view(padded, WINDOW)[::HOP][:frame_count]
    hann = np.hanning(WINDOW).astype(np.float32)
    freqs = np.fft.rfftfreq(WINDOW, 1 / RATE)
    bands = [(freqs >= a) & (freqs < b) for a, b in ((80, 300), (300, 1000), (1000, 3000), (3000, 7500))]
    rms = np.empty(frame_count, dtype=np.float32)
    novelty = np.zeros(frame_count, dtype=np.float32)
    prev = None
    for first in range(0, frame_count, 512):
        block = windows[first:first + 512]
        rms[first:first + len(block)] = np.sqrt(np.mean(block ** 2, axis=1))
        spec = np.log1p(20 * np.abs(np.fft.rfft(block * hann, axis=1)) / hann.sum())
        diff = np.maximum(0, np.diff(spec, axis=0, prepend=spec[:1] if prev is None else prev[None, :]))
        novelty[first:first + len(block)] = np.mean([diff[:, band].mean(axis=1) for band in bands], axis=0)
        prev = spec[-1]
    seconds = len(pcm) / RATE
    # Relative noise floor, bounded at -55 and -30 dBFS. This is signal activity,
    # not voice activity: accompaniment and percussive hits also count.
    threshold = max(10 ** (-55 / 20), min(10 ** (-30 / 20), float(rms.max()) * .035))
    active = rms >= threshold
    changes = np.flatnonzero(np.diff(np.r_[False, active, False]))
    islands = []
    for first, last in zip(changes[::2], changes[1::2]):
        if last - first < 3:
            continue
        start, end = round(first * HOP / RATE, 3), min(seconds, last * HOP / RATE)
        if islands and start - islands[-1]["end"] <= .12:
            islands[-1]["end"] = round(end, 3)
        else:
            islands.append({"start": start, "end": round(end, 3)})
    # Adaptive robust threshold. Keep the strongest peak within any 120 ms
    # neighborhood rather than accepting the earliest peak. No lexical labels.
    median = float(np.median(novelty))
    mad = float(np.median(np.abs(novelty - median)))
    cutoff = max(.0008, median + 2.5 * mad, float(np.percentile(novelty, 75)))
    selected = []
    for i in range(1, frame_count - 1):
        if not active[i] or novelty[i] < cutoff or novelty[i] < novelty[i-1] or novelty[i] <= novelty[i+1]:
            continue
        if selected and i - selected[-1] < 6:
            if novelty[i] > novelty[selected[-1]]:
                selected[-1] = i
        else:
            selected.append(i)
    events = [{"time": round(i * HOP / RATE, 3), "kind": "spectral_onset"} for i in selected]
    # 200 ms RMS envelope; dBFS, not a confidence score.
    envelope = [round(max(-100, 20 * math.log10(max(1e-5, float(np.sqrt(np.mean(
        rms[i:i + 10] ** 2)))))), 1) for i in range(0, frame_count, 10)]
    return {"decoded_seconds": round(seconds, 6), "frame_seconds": HOP / RATE,
            "envelope_step_seconds": .2, "rms_dbfs": envelope,
            "activity_threshold_dbfs": round(20 * math.log10(threshold), 1),
            "signal_activity": islands, "events": events}


def validate_guide(obj, audio_hash, duration):
    """Validate bounded advisory data before export or checkpoint reuse."""
    if (not isinstance(obj, dict) or obj.get("kind") != "studio-acoustic-guide" or obj.get("schema") != 1
            or obj.get("audio_sha256") != audio_hash or obj.get("method") != METHOD
            or obj.get("word_alignment") is not False):
        raise ValueError("invalid acoustic guide binding")
    def numeric(v, lo, hi):
        return type(v) in (int, float) and math.isfinite(v) and lo <= v <= hi
    if (not numeric(obj.get("decoded_seconds"), .025, MAX_SECONDS)
            or abs(obj["decoded_seconds"] - duration) > .1
            or obj.get("frame_seconds") != .02 or obj.get("envelope_step_seconds") != .2):
        raise ValueError("invalid acoustic guide clock")
    maximum = min(MAX_SECONDS, duration + .1)
    envelope = obj.get("rms_dbfs")
    if not isinstance(envelope, list) or not 1 <= len(envelope) <= MAX_SECONDS * 5 or not all(numeric(x, -100, 20) for x in envelope):
        raise ValueError("invalid acoustic envelope")
    events = obj.get("events")
    if not isinstance(events, list) or len(events) > MAX_EVENTS:
        raise ValueError("invalid acoustic events")
    previous = -1
    for event in events:
        if (not isinstance(event, dict) or event.get("kind") != "spectral_onset"
                or not numeric(event.get("time"), 0, maximum) or event["time"] <= previous):
            raise ValueError("invalid acoustic event clock")
        previous = event["time"]
    activity = obj.get("signal_activity")
    if (not isinstance(activity, list) or len(activity) > MAX_EVENTS
            or not numeric(obj.get("activity_threshold_dbfs"), -55, -30)):
        raise ValueError("invalid signal activity")
    previous = 0
    for region in activity:
        if (not isinstance(region, dict) or not numeric(region.get("start"), previous, maximum)
                or not numeric(region.get("end"), region["start"], maximum) or region["end"] <= region["start"]):
            raise ValueError("invalid signal activity clock")
        previous = region["end"]
    return {"events": len(events), "activity_regions": len(activity)}


def guide_for_audio(audio, draft, cache, budget_seconds=None):
    audio_hash = draft["audio_sha256"]
    if sha256(audio) != audio_hash:
        raise ValueError("acoustic guide audio changed")
    key = digest({"audio": audio_hash, "engine": sha256(Path(__file__)),
                  "decoder": sha256(Path(__file__).with_name("phonetic_pipeline.py")),
                  "numpy": np.__version__, "ffmpeg": run(["ffmpeg", "-version"]).decode()})
    with lock(cache):
        ck = Checkpoints(cache, key, budget_seconds)
        ck.state["expected_artifacts"] = 1
        ck.save()
        def build(path):
            result = measure(decode_pcm(audio))
            atomic_json(path, {**result, "schema": 1, "kind": "studio-acoustic-guide",
                               "audio_sha256": audio_hash, "method": METHOD, "word_alignment": False})
        def validate(path):
            return validate_guide(read_json(path), audio_hash, draft["audio_duration"])
        path, report = ck.get("guide.json", build, validate)
        result = read_json(path)
        validate_guide(result, audio_hash, draft["audio_duration"])
        if sha256(audio) != audio_hash:
            raise ValueError("acoustic guide audio changed during analysis")
        ck.completed()
        emit("acoustic_guide_ready", events=report["events"], reused=ck.reused)
        return result, {"signature": key, "built": ck.built, "reused": ck.reused}
