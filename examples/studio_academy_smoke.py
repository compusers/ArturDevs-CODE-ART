"""Reproducible synthetic end-to-end local candidate (not a narrated real lesson)."""
import argparse
import json
import wave
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from studio.media import ff
from studio.project import initialize,run_project
from studio.academy_lms import package
from studio.checkpoint import atomic_json
from studio.contract import sha256

def sample(root):
    root=Path(root).resolve()
    if root.exists():raise ValueError("smoke destination must be new")
    root.mkdir(parents=True)
    assets=root/"assets";assets.mkdir()
    for n,color in (("a","#182c45"),("b","#203c3c")):
        ff("-f","lavfi","-i",f"color=c={color}:s=640x360:r=30:d=3.5","-c:v","libx264","-pix_fmt","yuv420p",assets/(n+".mp4"))
    image=Image.new("RGBA",(180,120),(0,0,0,0));d=ImageDraw.Draw(image)
    d.rounded_rectangle((3,3,176,116),radius=18,fill="#1e9e81",outline="#b8f5df",width=4)
    d.ellipse((20,30,80,90),fill="#ffffff");d.line((85,60,150,60),fill="#ffffff",width=5)
    image.save(assets/"concept.png")
    for n,hz,seconds in (("music",220,6.5),("signal",660,1)):
        with wave.open(str(assets/(n+".wav")),"wb") as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(48000)
            t=np.arange(round(seconds*48000))/48000
            f.writeframes((3200*np.sin(2*np.pi*hz*t)).astype("<i2").tobytes())
    spec={"schema":1,"profile":"academy","quality":"preview","formats":["horizontal","vertical"],
          "clips":[{"file":"a.mp4","in":0,"out":3.5,"overlays":[{"file":"concept.png","start":.3,"end":3.4,"width":.4,"x":.1,"y":.5,"motion":{"x":.7,"y":.5,"ease":"smooth"}}]},
                   {"file":"b.mp4","in":0,"out":3.5,"transition":.5,"transition_kind":"fade"}],
          "audio":{"mode":"mix","tracks":[{"file":"music.wav","role":"music","start":0,"in":0,"out":6.5,"gain":.3},
                  {"file":"signal.wav","role":"sfx","start":4,"in":0,"out":1,"fade_in":.1,"fade_out":.1}]},
          "scene_events":[{"id":"idea","start":.2,"duration":2.6,"kind":"title","text":"Aprende un concepto","placement":"top","animation":"slide"},
                          {"id":"steps","start":3.5,"duration":2.6,"kind":"metric","text":"Ejemplo: pasos","target":3,"placement":"center"}],
          "captions":[{"start":.2,"end":2.8,"text":"Demostración técnica, sin narración."},{"start":3.5,"end":6.1,"text":"Contador de ejemplo; dato ficticio."}],
          "academy":{"title":"Academy · prueba técnica","caption_delivery":"player","template":"microlearning","objectives":["Comprobar el reloj audiovisual"],
                     "chapters":[{"time":0,"title":"Concepto"},{"time":3,"title":"Aplicación"}],
                     "hotspots":[{"id":"concept","start":.5,"end":2.8,"title":"Explorar ejemplo","description":"Marcador sintético para comprobar interactividad.","x":.5,"y":.55,"jump":3}],
                     "questions":[{"time":3,"prompt":"¿Qué representa este ejemplo?","options":["Un resultado real","Una prueba técnica"],"correct":1,"feedback":"Correcto. Es una prueba.","remediation":.5}]},
          "watermark":True,"covers":True,"segment_seconds":1}
    manifest=root/"spec.json";atomic_json(manifest,spec)
    project=root/"project";initialize(manifest,assets,project)
    delivery=run_project(project)
    pkg=package(delivery["output"],root/"academy-scorm.zip")
    result={"scope":"synthetic, no narration, no real learner or LMS","delivery":delivery,"package":pkg}
    atomic_json(root/"smoke-report.json",result)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);args=p.parse_args()
    print(json.dumps(sample(args.output),indent=2))
