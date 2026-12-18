"""Exact cumulative frame boundaries for ffconcat's microsecond clock."""
import re
from pathlib import Path
from studio.contract import FPS


def write_listing(path, parts):
    """Round cumulative frame boundaries, not individual durations."""
    previous = frames = 0
    lines = []
    for source, count in parts:
        name = Path(source).name
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or type(count) is not int or count <= 0:
            raise ValueError("invalid concat part")
        frames += count
        end = round(frames * 1_000_000 / FPS)
        duration = end - previous
        lines.append(f"file '{name}'\nduration {duration // 1_000_000}.{duration % 1_000_000:06d}\n")
        previous = end
    if not lines:
        raise ValueError("empty concat listing")
    Path(path).write_text("".join(lines), encoding="utf-8")
    return frames
