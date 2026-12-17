"""Technical QA for final MP4s; artistic review and narration continuity are separate."""
import argparse
import hashlib
import io
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path
from PIL import Image
from loop_motion import distance
from production_config import validate_snapshot, render_plan


def run(*args, timeout=120):
    return subprocess.run(args, check=True, capture_output=True, timeout=timeout).stdout


def frame_at(path, index):
    data = run("ffmpeg", "-v", "error", "-i", str(path), "-vf", f"select=eq(n\\,{index})",
               "-frames:v", "1", "-threads", "1", "-f", "image2pipe", "-vcodec", "png", "-")
    with Image.open(io.BytesIO(data)) as im:
        return im.convert("RGB")


def inspect(path, size, fps, frames, require_audio=True):
    """Inspect complete decode, stream properties, frame count, duration and seam."""
    if type(fps) is not int or fps not in (24, 25, 30) or type(frames) is not int or not 1 <= frames <= fps*120:
        raise ValueError("invalid expected clock")
    path = Path(path)
    if not path.is_file() or path.suffix.lower() != ".mp4":
        raise ValueError("MP4 required")
    duration = frames / fps
    probe = json.loads(run("ffprobe", "-v", "error", "-count_frames", "-show_streams",
                           "-show_format", "-of", "json", str(path)))
    video = [s for s in probe["streams"] if s["codec_type"] == "video"]
    audio = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    if len(video) != 1 or len(audio) > 1 or (require_audio and len(audio) != 1):
        raise ValueError("unexpected streams")
    v = video[0]
    if (v["codec_name"] != "h264" or v.get("pix_fmt") != "yuv420p"
            or [v["width"], v["height"]] != list(size)
            or Fraction(v["avg_frame_rate"]) != fps or Fraction(v["r_frame_rate"]) != fps
            or int(v["nb_read_frames"]) != frames):
        raise ValueError("video format or clock mismatch")
    # AAC can contain up to a packet of padding; require the declared media clock.
    tolerance = 1/fps + .01
    for stream in [v, *audio]:
        start = float(stream.get("start_time", 0))
        actual = float(stream["duration"])
        if not math.isfinite(start) or not math.isfinite(actual) or abs(start) > tolerance or abs(actual-duration) > tolerance:
            raise ValueError("stream clock mismatch")
    container_duration = float(probe["format"]["duration"])
    if not math.isfinite(container_duration) or abs(container_duration-duration) > tolerance:
        raise ValueError("container clock mismatch")
    timing = json.loads(run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
                            "-show_entries", "frame=best_effort_timestamp_time", "-of", "json", str(path)))["frames"]
    if len(timing) != frames or any(abs(float(f["best_effort_timestamp_time"])-i/fps) > .001
                                   for i, f in enumerate(timing)):
        raise ValueError("nonuniform video timestamps")
    run("ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-map", "0:v:0", "-map", "0:a:0?",
        "-f", "null", "-")
    first = frame_at(path, 0)
    last = frame_at(path, frames-1)
    if max(hi for _, hi in first.getextrema()) < 16:
        raise ValueError("black opening")
    result = {"size": list(size), "fps": fps, "frames": frames, "duration": duration,
              "decoded": True, "opening_nonblack": True, "encoded_seam_mad": distance(first, last)}
    if audio:
        a = audio[0]
        channels, rate = int(a["channels"]), int(a["sample_rate"])
        if a["codec_name"] != "aac" or channels not in (1, 2) or not 8000 <= rate <= 48000:
            raise ValueError("unsupported audio format")
        # Bounds the decoded PCM to the expected timeline plus one second.
        pcm = run("ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-t", str(duration+1),
                  "-f", "s16le", "-acodec", "pcm_s16le", "-")
        if not pcm or len(pcm) % (channels*2):
            raise ValueError("invalid decoded audio")
        sample_count = len(pcm)//(channels*2)
        if abs(sample_count/rate-duration) > tolerance:
            raise ValueError("decoded audio clock mismatch")
        first_samples = [int.from_bytes(pcm[i:i+2], "little", signed=True) for i in range(0, channels*2, 2)]
        last_samples = [int.from_bytes(pcm[i:i+2], "little", signed=True) for i in range(len(pcm)-channels*2, len(pcm), 2)]
        result["audio"] = {"codec": "aac", "sample_rate": rate, "channels": channels,
                           "samples_per_channel": sample_count, "pcm_sha256": hashlib.sha256(pcm).hexdigest(),
                           "boundary_jump": max(abs(a-b) for a, b in zip(first_samples, last_samples))/32768}
    else:
        result["audio"] = None
    return result


def inspect_dual(horizontal, vertical, fps, frames, require_audio=True):
    reports = {"horizontal": inspect(horizontal, (1920, 1080), fps, frames, require_audio),
               "vertical": inspect(vertical, (1080, 1920), fps, frames, require_audio)}
    if reports["horizontal"]["audio"] != reports["vertical"]["audio"]:
        raise ValueError("decoded audio differs between formats")
    return reports


def inspect_configured(paths, configuration, configuration_sha256, frames):
    """Check exact configured format set, duration cap and expected audio, including silent exports."""
    requirements = render_plan(validate_snapshot(configuration, configuration_sha256))
    if not isinstance(paths, dict) or set(paths) != set(requirements["outputs"]):
        raise ValueError("output set does not match configuration")
    if type(frames) is not int or not 1 <= frames <= requirements["max_frames"]:
        raise ValueError("output exceeds configured clock")
    audio_required = requirements["audio_required"]
    reports = {name: inspect(paths[name], size, requirements["fps"], frames, audio_required)
               for name, size in requirements["outputs"].items()}
    if not audio_required and any(r["audio"] is not None for r in reports.values()):
        raise ValueError("unexpected audio in fully silent production")
    if len(reports) == 2 and reports["horizontal"]["audio"] != reports["vertical"]["audio"]:
        raise ValueError("decoded audio differs between formats")
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("horizontal", type=Path)
    parser.add_argument("vertical", type=Path)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--frames", type=int, required=True)
    parser.add_argument("--silent-fixture", action="store_true")
    args = parser.parse_args()
    print(json.dumps(inspect_dual(args.horizontal, args.vertical, args.fps, args.frames,
                                 not args.silent_fixture), indent=2))
