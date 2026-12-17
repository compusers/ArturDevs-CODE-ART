"""Optional visual seam: authored match-cut or short return blend, before overlays."""
from PIL import Image, ImageChops, ImageStat


def distance(a, b):
    """Mean RGB absolute difference, normalized to 0..1; not a perceptual score."""
    if a.mode != "RGB" or b.mode != "RGB" or a.size != b.size:
        raise ValueError("seam requires equal RGB frames")
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / (3 * 255)


class SeamlessLoop:
    """Keep frame count, timestamps and captions intact; never edit the audio."""

    def __init__(self, spec, frames, fps):
        if not isinstance(spec, dict) or set(spec) - {"mode", "transition_frames", "max_mad"}:
            raise ValueError("invalid loop configuration")
        self.mode = spec.get("mode", "off")
        if self.mode not in ("off", "match-cut", "return-blend"):
            raise ValueError("unknown loop mode")
        self.frames = frames
        self.window = spec.get("transition_frames", min(fps, frames // 2))
        self.max_mad = spec.get("max_mad", .035)
        if type(self.max_mad) not in (int, float) or not 0 <= self.max_mad <= 1:
            raise ValueError("invalid loop threshold")
        if self.mode != "off" and frames < 3:
            raise ValueError("loop requires at least three frames")
        if self.mode == "return-blend" and (type(self.window) is not int or not 2 <= self.window <= min(2 * fps, frames // 2)):
            raise ValueError("invalid return window")
        if self.mode != "return-blend" and "transition_frames" in spec:
            raise ValueError("transition_frames applies to return-blend")
        self.first = None
        self.previous = None
        self.last = None
        self.first_step = None
        self.last_step = None

    def apply(self, image, index):
        if self.mode == "off":
            return image
        if index == 0:
            self.first = image.copy()
        elif self.first is None:
            raise ValueError("loop must render sequentially from frame zero")
        if self.mode == "return-blend":
            start = self.frames - self.window
            if index >= start:
                u = (index - start) / (self.window - 1)
                image = Image.blend(image, self.first, u*u*(3-2*u))
        if index == 1:
            self.first_step = distance(self.first, image)
        if index == self.frames - 1:
            self.last = image.copy()
            self.last_step = distance(self.previous, image)
        if index == self.frames - 2:
            self.previous = image.copy()
        return image

    def report(self):
        if self.mode == "off":
            return {"mode": "off"}
        if self.last is None:
            raise ValueError("incomplete loop")
        mad = distance(self.first, self.last)
        return {"mode": self.mode, "base_mad": mad, "max_mad": self.max_mad,
                "first_step_mad": self.first_step, "last_step_mad": self.last_step,
                "passed": mad <= self.max_mad,
                "scope": "unencoded visual base; excludes decorate and audio"}
