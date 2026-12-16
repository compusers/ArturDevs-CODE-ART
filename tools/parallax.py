"""Bounded 2.5D camera; depth is an authored plane, not reconstructed 3D."""
import math


def bounded(v, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError("invalid camera parameter")
    return v


class Camera:
    limits = {"x": (-.25, .25, 0), "y": (-.25, .25, 0), "zoom": (.8, 1.4, 1)}

    def __init__(self, tracks, duration):
        if set(tracks)-set(self.limits):
            raise ValueError("unknown camera track")
        self.tracks = tracks
        for name, keys in tracks.items():
            if not 1 <= len(keys) <= 128:
                raise ValueError("camera keyframe budget")
            prev = -1
            for t, v in keys:
                bounded(t, 0, duration)
                bounded(v, *self.limits[name][:2])
                if t <= prev:
                    raise ValueError("unordered camera keys")
                prev = t

    def project(self, p, depth, t, interpolate):
        if depth is None:
            return p
        bounded(depth, 0, 1)
        x, y, zoom = (interpolate(self.tracks[k], t) if k in self.tracks else self.limits[k][2] for k in ("x", "y", "zoom"))
        factor = .2+.8*depth
        scale = 1+(zoom-1)*factor
        return dict(p, x=.5+(p["x"]-.5)*scale-x*factor, y=.5+(p["y"]-.5)*scale-y*factor, scale=p["scale"]*scale)
