"""Intensity-scaled grading presets, never arbitrary filter strings."""
# brightness, contrast offset, saturation offset, red shadows, blue shadows, red highlights, blue highlights
GRADES={
    "natural":(0,0,0,0,0,0,0),
    "teal-orange":(0,.12,.1,-.08,.12,.12,-.08),
    "golden":(.015,.06,.12,.03,-.06,.1,-.13),
    "noir":(-.02,.25,-1,0,0,0,0),
    "vintage":(.025,-.12,-.25,.05,-.03,.06,-.05),
    "cyberpunk":(-.025,.17,.24,.12,.13,.08,.12),
    "dark":(-.05,.18,-.22,-.02,.06,0,.02),
    "cold":(0,.08,-.12,-.06,.12,-.08,.1),
    "dreamy":(.035,-.12,-.16,.04,.045,.05,.055),
}

def filters(name,intensity):
    b,c,s,rs,bs,rh,bh=(v*intensity or 0.0 for v in GRADES[name])
    return [f"eq=brightness={b:.5f}:contrast={1+c:.5f}:saturation={1+s:.5f}",
            f"colorbalance=rs={rs:.5f}:bs={bs:.5f}:rh={rh:.5f}:bh={bh:.5f}"]
