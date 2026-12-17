"""Render one reviewed composition. Caller owns approval and audio synchronization."""
import argparse
import json
import subprocess
from pathlib import Path
from motion import Composition
from loop_motion import SeamlessLoop


def render(spec, root, output, decorate=None):
    comp = Composition(spec, root)
    loop = SeamlessLoop(spec.get("loop", {}), comp.frames, comp.fps)

    def frame(index):
        im = loop.apply(comp.frame(index), index)
        if decorate is not None:
            im = decorate(im, index/comp.fps)
        if im.size != (comp.w, comp.h) or im.mode != "RGB":
            raise ValueError("overlay must preserve RGB frame dimensions")
        return im
    output = Path(output)
    if output.suffix != ".mp4" or output.exists() or output.with_suffix(".png").exists():
        raise ValueError("new MP4 output required")
    # A silent technical clip is intentional; audio mux is a separate production step.
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{comp.w}x{comp.h}", "-r", str(comp.fps),
           "-i", "pipe:0", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "fast",
           "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    try:
        first = None
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            try:
                for i in range(comp.frames):
                    im = frame(i)
                    if i == 0:
                        first = im.copy()
                    proc.stdin.write(im.tobytes())
            except BaseException:
                proc.kill()
                raise
            finally:
                proc.stdin.close()
            if proc.wait():
                raise RuntimeError("ffmpeg failed")
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(output), "-f", "null", "-"], check=True)
        report = loop.report()
        if report.get("passed") is False:
            raise ValueError(f"visual loop seam exceeds threshold: {report['base_mad']:.4f}")
        first.save(output.with_suffix(".png"))
    except BaseException:
        output.unlink(missing_ok=True)
        output.with_suffix(".png").unlink(missing_ok=True)
        raise
    return {"frames": comp.frames, "fps": comp.fps, "size": [comp.w, comp.h], "duration": comp.duration, "audio": False, "loop": report}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--assets", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.manifest.stat().st_size > 1_000_000:
        p.error("manifest too large")
    print(json.dumps(render(json.loads(a.manifest.read_text()), a.assets, a.output)))
