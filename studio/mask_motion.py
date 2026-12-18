"""Manually keyed moving blur region. Not automatic object tracking."""
from studio.contract import FPS
from studio.semantic_motion import overlay_position

def blur_geometry(region,size,frames):
    w,h=size
    x,y,rw,rh=region["from"] if isinstance(region,dict) else region
    bw,bh=max(2,int(rw*w)//2*2),max(2,int(rh*h)//2*2)
    if not isinstance(region,dict):
        return min(w-bw,int(x*w)//2*2),min(h-bh,int(y*h)//2*2),bw,bh
    dx,dy=region["to"]
    event={"x":x,"y":y,"start":0,"end":max(1,frames-1)/FPS,
           "motion":{"x":dx,"y":dy,"ease":region.get("ease","linear")}}
    # Chroma-aligned coordinates match crop and re-overlay.
    bx=f"min({w-bw},2*floor({w}*{overlay_position(event,'x')}/2))"
    by=f"min({h-bh},2*floor({h}*{overlay_position(event,'y')}/2))"
    return bx,by,bw,bh
