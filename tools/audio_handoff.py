"""Inspect real downloaded or attached MP3/WAV bytes; no provider requests or regeneration."""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

MAX_BYTES = 30 * 1024 * 1024
MAX_SECONDS = 120
TOLERANCE = .25


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, timeout=45).stdout


def inspect_track(root, track):
    root = Path(root).resolve()
    filename = track.get("filename")
    if not isinstance(filename, str):
        raise ValueError("invalid track filename")
    rel = Path(filename)
    if rel.is_absolute() or len(rel.parts) != 1 or rel.name != filename or rel.suffix.lower() not in (".mp3", ".wav"):
        raise ValueError("track filename must be a local MP3/WAV basename")
    path = root / rel
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= MAX_BYTES:
        raise ValueError("missing, unsafe or oversized track")
    probe = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)))
    audio = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    others = [s for s in probe["streams"] if s["codec_type"] != "audio" and not s.get("disposition", {}).get("attached_pic")]
    if len(audio) != 1 or others:
        raise ValueError("exactly one audio stream required")
    stream = audio[0]
    codec = stream["codec_name"]
    if (rel.suffix.lower() == ".mp3" and codec != "mp3") or (rel.suffix.lower() == ".wav" and not codec.startswith("pcm_")):
        raise ValueError("container/codec mismatch")
    duration = float(probe["format"]["duration"])
    if not math.isfinite(duration) or not 0 < duration <= MAX_SECONDS + TOLERANCE:
        raise ValueError("invalid container duration")
    rate, channels = int(stream["sample_rate"]), int(stream["channels"])
    if not 8000 <= rate <= 48000 or channels not in (1, 2):
        raise ValueError("invalid sample rate or channel count")
    pcm = run("ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-map", "0:a:0",
              "-t", str(MAX_SECONDS + 1), "-acodec", "pcm_s16le", "-f", "s16le", "-")
    if not pcm or len(pcm) % (2 * channels):
        raise ValueError("invalid decoded audio")
    decoded = len(pcm) / (2 * channels * rate)
    if not 0 < decoded <= MAX_SECONDS or abs(decoded-duration) > TOLERANCE:
        raise ValueError("invalid duration or incomplete decode")
    expected = track.get("expected_duration_seconds")
    if expected is not None and (type(expected) not in (float,int) or not math.isfinite(expected) or
                                 not 0 < expected <= MAX_SECONDS+TOLERANCE or abs(decoded-expected)>TOLERANCE):
        raise ValueError("decoded duration differs from provider/manifest")
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024*1024), b""):
            hasher.update(chunk)
    sha = hasher.hexdigest()
    if track.get("sha256") is not None and track["sha256"] != sha:
        raise ValueError("audio hash mismatch")
    return {"id": track["id"], "filename": filename, "status": "decoded", "codec": codec,
            "channels": channels, "sample_rate": rate, "container_duration": duration,
            "decoded_duration": decoded, "sha256": sha}


def validate(manifest, root):
    if not isinstance(manifest, dict) or manifest.get("schema") != 1:
        raise ValueError("invalid audio manifest")
    tracks = manifest.get("tracks")
    if not isinstance(tracks, list) or not 1 <= len(tracks) <= 20:
        raise ValueError("invalid audio track list")
    ids, filenames = set(), set()
    results = []
    for track in tracks:
        if not isinstance(track, dict) or not isinstance(track.get("id"), str) or not track["id"] or track["id"] in ids:
            raise ValueError("invalid or duplicate track id")
        ids.add(track["id"])
        filename = track.get("filename")
        if not isinstance(filename, str) or filename.casefold() in filenames:
            raise ValueError("missing or duplicate filename")
        filenames.add(filename.casefold())
        try:
            results.append(inspect_track(root, track))
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            results.append({"id": track["id"],"filename":filename,"status":"blocked","reason":str(exc)[:300]})
    return {"status":"ready" if all(r["status"]=="decoded" for r in results) else "awaiting_audio",
            "tracks":results,"note":"Technical validation only; verify spoken text, voice, audibility and authorization independently."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("--audio-dir",type=Path,required=True)
    p.add_argument("--report",type=Path)
    args=p.parse_args()
    try:
        if args.manifest.stat().st_size > 1024*1024:
            raise ValueError("manifest too large")
        result=validate(json.loads(args.manifest.read_text(encoding="utf-8")), args.audio_dir)
        raw=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
        if args.report:
            args.report.write_text(raw,encoding="utf-8")
        print(raw,end="")
        return 0 if result["status"]=="ready" else 2
    except (OSError,ValueError,KeyError,TypeError) as exc:
        p.exit(2,f"Blocked: {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
