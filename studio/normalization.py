"""Recoverable normalization for stateless, frame-aligned 30fps source cuts."""
from studio.contract import FPS
from studio.media import ff, verify
from studio.concat_clock import write_listing

def eligible(clip, source):
    return (clip["speed"] == 1 and not clip["stabilize"] and not clip["fade"]
            and not clip["overlays"] and not any(isinstance(r,dict) for r in clip.get("blur",{}).values()) and source.get("fps") == source.get("nominal_fps") == "30/1"
            and abs(clip["in"]*FPS-round(clip["in"]*FPS)) < .0001)

def normalize_recoverable(ck, clip, root, work, name, size, index, limit, inventory, normalize,engine):
    from studio.checkpoint import digest
    source_names=[clip["file"]]+([clip["lut"]] if clip["lut"] else [])+[o["file"] for o in clip["overlays"]]
    dep=digest({"engine":engine,"stage":"normalize","clip":clip,"size":size,"format":name,
                "sources":{k:inventory[k] for k in source_names},"chunk":limit})
    prefix = f"{name}-source-{index:03}"
    if clip["frames"] <= limit or not eligible(clip, inventory[clip["file"]]):
        return ck.get(prefix+".mp4", lambda p: normalize(clip,root,work,name,size,index,p),
                      lambda p: verify(p,size,clip["frames"],False),dependency=dep)[0]
    parts = []
    for start in range(0, clip["frames"], limit):
        count = min(limit,clip["frames"]-start)
        part = {**clip, "in":clip["in"]+start/FPS, "frames":count}
        part["out"] = part["in"]+count/FPS
        path,_ = ck.get(f"{prefix}-part-{start:06}.mp4",
                        lambda p: normalize(part,root,work,name,size,index,p),
                        lambda p: verify(p,size,count,False),dependency=digest({"parent":dep,"start":start,"count":count}))
        parts.append((path,count))
    def join(dest):
        listing=work/(prefix+".txt")
        if write_listing(listing, parts) != clip["frames"]:
            raise ValueError("normalization concat frame count mismatch")
        ff("-f","concat","-safe","1","-i",listing,"-map","0:v:0","-c","copy","-video_track_timescale","90000",dest,cwd=work)
    return ck.get(prefix+".mp4",join,lambda p:verify(p,size,clip["frames"],False),dependency=dep)[0]
