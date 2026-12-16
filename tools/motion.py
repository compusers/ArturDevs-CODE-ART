"""Bounded, deterministic RGBA layer compositor. No network or skeletal rig."""
import hashlib
import math
import random
from pathlib import Path
from PIL import Image, ImageFilter
from parallax import Camera

FIELDS = {"x": (0, 1, .5), "y": (0, 1, .5), "scale": (.05, 4, 1),
          "rotation": (-360, 360, 0), "opacity": (0, 1, 1), "glow": (0, 1, 0)}


def number(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError("numeric value out of bounds")
    return value


def track(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            u = (t-a)/(b-a)
            u = u*u*(3-2*u)
            return x+(y-x)*u
    return keys[-1][1]


def particles(asset, seed, count, start, end):
    """Reusable deterministic burst of independent sprite tracks."""
    number(count, 1, 32)
    if type(count) is not int or end <= start:
        raise ValueError("invalid particle burst")
    rng = random.Random(seed)
    return [{"asset": asset, "width": .022, "start": start, "end": end,
             "tracks": {"x": [[start, .5], [end, rng.uniform(.12, .88)]],
                        "y": [[start, .5], [end, rng.uniform(.12, .88)]],
                        "opacity": [[start, 0], [start+(end-start)*.2, .9], [end, 0]]}}
            for _ in range(count)]


def load_asset(root, spec):
    rel = Path(spec["path"])
    if rel.is_absolute() or not rel.parts or ".." in rel.parts:
        raise ValueError("unsafe path")
    path = root / rel
    if any(p.is_symlink() for p in (path, *path.parents) if root in p.parents):
        raise ValueError("symlink prohibited")
    if not path.is_file() or path.stat().st_size > 25_000_000:
        raise ValueError("missing or oversized asset")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError("asset hash mismatch")
    from io import BytesIO
    with Image.open(BytesIO(data)) as im:
        if im.format not in {"PNG", "JPEG", "WEBP"} or im.width*im.height > 8_400_000 or getattr(im, "n_frames", 1) != 1:
            raise ValueError("unsupported image")
        return im.convert("RGBA")


class Composition:
    def __init__(self, spec, root):
        self.w, self.h = spec["size"]
        self.fps, self.frames = spec["fps"], spec["frames"]
        if any(type(v) is not int for v in (self.w, self.h, self.fps, self.frames)):
            raise ValueError("integer dimensions and frame count required")
        if not (min(self.w, self.h) >= 64 and max(self.w, self.h) <= 1920 and self.w%2 == self.h%2 == 0 and self.w*self.h <= 2_073_600 and self.fps in (24, 25, 30) and 1 <= self.frames <= self.fps*120):
            raise ValueError("unsupported output")
        self.duration = self.frames/self.fps
        self.camera = Camera(spec.get("camera", {}), self.duration)
        root = Path(root).resolve()
        assets = spec["assets"]
        layers = spec["layers"]
        if not 1 <= len(assets) <= 64 or not 1 <= len(layers) <= 96:
            raise ValueError("asset or layer limit")
        self.images = {}
        pixels = 0
        for name, value in assets.items():
            im = load_asset(root, value)
            pixels += im.width*im.height
            if pixels > 24_000_000:
                raise ValueError("asset pixel budget")
            self.images[name] = im
        self.layers = []
        for layer in layers:
            if layer["asset"] not in self.images:
                raise ValueError("unknown asset")
            start = number(layer.get("start", 0), 0, self.duration)
            end = number(layer.get("end", self.duration), start, self.duration)
            if end <= start:
                raise ValueError("empty layer interval")
            width = number(layer.get("width", 1), .005, 1)
            tracks = layer.get("tracks", {})
            if set(tracks)-set(FIELDS):
                raise ValueError("unknown track")
            for name, keys in tracks.items():
                lo, hi, _ = FIELDS[name]
                if not 1 <= len(keys) <= 128:
                    raise ValueError("keyframe budget")
                previous = -1
                for time, value in keys:
                    number(time, start, end)
                    number(value, lo, hi)
                    if time <= previous:
                        raise ValueError("unordered keyframes")
                    previous = time
            depth = layer.get("depth")
            if depth is not None:
                number(depth, 0, 1)
            self.layers.append((layer["asset"], start, end, width, tracks, depth))

    def frame(self, index):
        if type(index) is not int or not 0 <= index < self.frames:
            raise ValueError("frame outside timeline")
        t = index/self.fps
        canvas = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 255))
        for asset, start, end, width, tracks, depth in self.layers:
            if not start <= t < end:
                continue
            p = {k: track(tracks[k], t) if k in tracks else v[2] for k, v in FIELDS.items()}
            p = self.camera.project(p, depth, t, track)
            if not p["opacity"]:
                continue
            src = self.images[asset]
            w = max(1, round(self.w*width*p["scale"]))
            h = max(1, round(w*src.height/src.width))
            if w*h > 8_400_000 or max(w, h) > 4096:
                raise ValueError("transformed layer budget")
            im = src.resize((w, h), Image.Resampling.BICUBIC)
            if p["rotation"]:
                im = im.rotate(p["rotation"], Image.Resampling.BICUBIC, expand=True)
            if p["opacity"] < 1:
                im.putalpha(im.getchannel("A").point(lambda a: round(a*p["opacity"])))
            xy = (round(p["x"]*self.w-im.width/2), round(p["y"]*self.h-im.height/2))
            if p["glow"]:
                pad = 18
                halo = Image.new("RGBA", (im.width+2*pad, im.height+2*pad))
                halo.paste(im, (pad, pad))
                halo = halo.filter(ImageFilter.GaussianBlur(7))
                halo.putalpha(halo.getchannel("A").point(lambda a: round(a*p["glow"])))
                canvas.alpha_composite(halo, (xy[0]-pad, xy[1]-pad))
            canvas.alpha_composite(im, xy)
        return canvas.convert("RGB")
