"""Rebuild a music edit against a different immutable master; never fabricate lyrics."""
import copy
from pathlib import Path
from studio.contract import FPS, MAX_SECONDS, boolean, fields, frames, number, sha256, source
from studio.media import duration, probe

EXTENSIONS=(".mp3",".wav",".m4a",".aac",".flac",".ogg")

def validate_revision(value, root, audio, total):
    fields(value,("method","old_frames","target_frames","audio_sha256","reviewed"),
           ("method","old_frames","target_frames","audio_sha256","reviewed"))
    if value["method"]!="proportional-retime" or type(value["old_frames"]) is not int or not 1<=value["old_frames"]<=FPS*MAX_SECONDS:
        raise ValueError("invalid music clock revision")
    if audio["mode"]!="master" or type(value["target_frames"]) is not int or value["target_frames"]!=total:
        raise ValueError("music clock revision does not match the timeline")
    if value["audio_sha256"]!=sha256(source(root,audio["file"],EXTENSIONS)):
        raise ValueError("music clock revision belongs to another master")
    if not boolean(value["reviewed"]):
        raise ValueError("review retimed edit and performance synchronization before render")
    return dict(value)

def allocate(lengths, target):
    """Cumulative rounding keeps total exact without drift across cuts."""
    total=sum(lengths); cumulative=0; previous=0; result=[]
    for n in lengths:
        cumulative+=n
        endpoint=round(cumulative*target/total)
        result.append(endpoint-previous);previous=endpoint
    return result

def reclock(manifest, root, new_master, caption_mode):
    from studio.contract import resolve
    if manifest.get("profile")!="music":
        raise ValueError("reclock requires the music profile")
    if manifest.get("scene_events"):
        raise ValueError("reclock requires explicit re-authoring of temporal scene events; remove or revise them first")
    if caption_mode not in ("off","phrase","karaoke"):
        raise ValueError("choose off, phrase or karaoke explicitly")
    template=copy.deepcopy(manifest)
    template.pop("music_revision",None);template.pop("lyrics_alignment",None)
    template.pop("captions",None);template["caption_mode"]="off"
    template["audio"]={"mode":"silent"}
    old=resolve(template,root)
    master=source(root,new_master,EXTENSIONS)
    measured=duration(probe(master),"audio")
    target=frames(measured)
    if not 3<=target<=MAX_SECONDS*FPS:
        raise ValueError("master outside supported timeline")
    # Keep transition lengths; allocate gross video frames including transitions.
    gross=target+sum(c["transition"] for c in old["clips"])
    lengths=allocate([c["frames"] for c in old["clips"]],gross)
    for raw,c,n in zip(template["clips"],old["clips"],lengths):
        if n<3:raise ValueError("target requires cuts too short; edit manually")
        speed=(c["out"]-c["in"])*FPS/n
        if not .5<=speed<=2:
            raise ValueError("target requires speed outside 0.5–2; add/remove approved footage")
        raw["speed"]=speed
        # Keep overlay/fade positions meaningful relative to the new clip length.
        ratio=n/c["frames"]
        if "fade" in raw:raw["fade"]=round(raw["fade"]*ratio*FPS)/FPS
        for overlay in raw.get("overlays",[]):
            overlay["start"]*=ratio;overlay["end"]*=ratio
    template["audio"]={"mode":"master","file":str(master.relative_to(Path(root).resolve()))}
    # Validate the exact frame clock with captions disabled, before setting the requested mode.
    checked=resolve(template,root)
    if checked["frames"]!=target:raise ValueError("unable to quantize music clock exactly")
    template["caption_mode"]=caption_mode
    template["music_revision"]={"method":"proportional-retime","old_frames":old["frames"],
        "target_frames":target,"audio_sha256":sha256(master),"reviewed":False}
    return template,{"old_seconds":old["duration"],"new_seconds":target/FPS,
        "audio_seconds":measured,"delta_seconds":target/FPS-old["duration"],
        "review_required":True,"lyrics_required":caption_mode!="off",
        "warning":"Retiming changes visual speed; review lip/performance synchronization, and add fresh observed lyric cues."}
