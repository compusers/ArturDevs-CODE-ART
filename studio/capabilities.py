"""Local readiness report; no installation, network or claims of perceptual quality."""
import importlib.util
import os
import shutil
import sys
from studio.execution import command
from studio.contract import VERSION

def doctor(phonetic_model=None,asr_model_dir=None,asr_manifest=None):
    tools={}
    for program in ("ffmpeg","ffprobe"):
        if not shutil.which(program):tools[program]={"available":False};continue
        try:tools[program]={"available":True,"version":command([program,"-version"],timeout=10).decode(errors="replace").splitlines()[0]}
        except (RuntimeError,OSError):tools[program]={"available":False}
    if tools.get("ffmpeg",{}).get("available"):
        filters=command(["ffmpeg","-hide_banner","-filters"],timeout=10).decode(errors="replace")
        encoders=command(["ffmpeg","-hide_banner","-encoders"],timeout=10).decode(errors="replace")
        tools["ffmpeg"]["required_filters"]=all(f" {name} " in filters for name in ("ass","xfade","scale","overlay","lut3d"))
        tools["ffmpeg"]["mix_filters"]=all(f" {name} " in filters for name in ("adelay","amix","sidechaincompress","alimiter","afftdn"))
        tools["ffmpeg"]["required_encoders"]=all(f" {name} " in encoders for name in ("libx264","aac"))
    dependencies={name:importlib.util.find_spec(name) is not None for name in ("PIL","numpy","faster_whisper","playwright")}
    from studio.phonetic_model import readiness
    from studio.asr_backend import readiness as asr_readiness
    asr=asr_readiness(asr_model_dir,asr_manifest)
    return {"stock_media":{"local_import_ready":bool(all(tools.get(x,{}).get("available") for x in ("ffmpeg","ffprobe"))),"network_opt_in":True,"provider_keys":{k:bool(os.getenv(k)) for k in ("PIXABAY_API_KEY","PEXELS_API_KEY")},"provider_live_verified":False,"free_only":True},"geo_motion":{"local_ready":bool(dependencies["PIL"] and all(tools.get(x,{}).get("available") for x in ("ffmpeg","ffprobe"))),"modes":["2d","3d"],"network_required":False}, "acoustic_guide":{"available":bool(dependencies["numpy"] and all(tools.get(x,{}).get("available") for x in ("ffmpeg","ffprobe"))),
                              "requires_weights":False,"word_alignment":False,"provider_calls":False},
            "phonetic":readiness(phonetic_model),"version":VERSION,"python":sys.version.split()[0],"tools":tools,"dependencies":dependencies,
            "local_asr_ready":asr["ready_to_attempt"],"asr":asr,"note":"ASR additionally requires supplied verified local weights and song accuracy review."}
