"""Reproducible synthetic Full HD audiovisual lab; no third-party art or voice."""
import argparse
import hashlib
import json
import subprocess
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from captions import Captions
from concept_motion import overlay
from data_motion import panel
from media_qa import inspect_dual
from motion import Composition
from motion_render import render
from loop_motion import distance

FRAMES = 90
FPS = 30
DURATION = FRAMES / FPS
HERE = Path(__file__).resolve().parents[1]


def asset(path, image):
    image.save(path)
    return {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def composition(root, size, logo):
    w, h = size
    bg = Image.new("RGB", size, "#102638")
    d = ImageDraw.Draw(bg)
    for i in range(0, max(w, h), 72):
        d.line((0, i, w, i), fill="#18384a", width=2)
        d.line((i, 0, i, h), fill="#18384a", width=2)
    orb = Image.new("RGBA", (400, 400))
    d = ImageDraw.Draw(orb)
    d.ellipse((8, 8, 392, 392), fill="#30b8bf", outline="#99ede7", width=8)
    d.ellipse((115, 115, 285, 285), fill="#102638", outline="#e6fdfa", width=5)
    d.ellipse((184, 184, 216, 216), fill="#f6cd71")
    assets = {"bg": asset(root/"bg.png", bg), "orb": asset(root/"orb.png", orb),
              "logo": {"path": logo.name, "sha256": hashlib.sha256(logo.read_bytes()).hexdigest()}}
    last = (FRAMES-1)/FPS
    return {"size": size, "fps": FPS, "frames": FRAMES, "assets": assets,
            "camera": {"zoom": [[0, 1.1], [1.4, 1], [last, 1.1]]},
            "layers": [
                {"asset": "bg", "width": 1, "depth": .3},
                {"asset": "orb", "width": min(w,h)/w*.35, "depth": .8, "tracks": {
                    "x": [[0,.5], [1.4,.37], [last,.5]],
                    "scale": [[0,1.7], [1.4,.8], [last,1.7]],
                    "glow": [[0,.2], [1.4,.75], [last,.2]]}},
                {"asset": "logo", "width": min(w,h)/w*.10, "tracks": {"x": [[0,.10]], "y": [[0,.10]], "opacity": [[0,.85]]}}
            ],
            "loop": {"mode": "match-cut", "max_mad": .01}}


def decorator(size, font_path):
    w, h = size
    font = ImageFont.truetype(str(font_path), 42)
    small = ImageFont.truetype(str(font_path), 30)
    cues = [{"words": [{"text": "Una", "start":0,"end":.35}, {"text":"idea.", "start":.35,"end":.8}]},
            {"words":[{"text":"En", "start":.9,"end":1.2}, {"text":"movimiento.", "start":1.2,"end":1.9}]},
            {"words":[{"text":"Todo", "start":2.25,"end":2.5}, {"text":"comienza", "start":2.5,"end":2.75},
                      {"text":"con…", "start":2.75,"end":3}]}]
    captions = Captions(cues, DURATION)
    def decorate(im, t):
        if .8 <= t < 2.2:
            box = (int(w*.12), int(h*.60), int(w*.76), 100)
            im = panel(im, box, small, t, [{"label":"Demo", "keys":[[0,0],[2,100]]}], 100, "progress", "%")
            box = (int(w*.12), int(h*.72), int(w*.76), 100)
            im = overlay(im, box, small, t, "flow", {"nodes":["Idea","Acción","Resultado"]})
        return captions.draw(im, t, font, y=.82)
    return decorate


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--font", type=Path, required=True)
    args = p.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    logo = root/"logo.png"
    subprocess.run(["inkscape", str(HERE/"assets/branding/ArturDevs-CodeArt-Blanco-Plata.svg"),
                    "--export-type=png", f"--export-filename={logo}", "--export-width=300"], check=True)
    mix = root/"mix.m4a"
    subprocess.run(["ffmpeg","-v","error","-n","-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=3",
                    "-af","volume=0.12,afade=t=in:d=0.025,afade=t=out:st=2.975:d=0.025",
                    "-c:a","aac","-b:a","128k",str(mix)], check=True)
    report = {"fixture": "synthetic geometry and control tone, no narration", "renders": {}, "comparison": {}}
    for name, size in [("horizontal",(1920,1080)), ("vertical",(1080,1920))]:
        assets = root/name
        assets.mkdir()
        local_logo = assets/logo.name
        shutil.copyfile(logo, local_logo)
        spec = composition(assets, size, local_logo)
        # Compare a deliberate non-returning authored timeline on the same fixture.
        base = Composition(spec, assets)
        spec_no_return = json.loads(json.dumps(spec))
        spec_no_return["camera"]["zoom"] = [[0,1.1],[1.4,1]]
        spec_no_return["layers"][1]["tracks"]["scale"] = [[0,1.7],[1.4,.8]]
        spec_no_return["layers"][1]["tracks"]["x"] = [[0,.5],[1.4,.37]]
        spec_no_return["layers"][1]["tracks"]["glow"] = [[0,.2],[1.4,.75]]
        nonreturn = Composition(spec_no_return, assets)
        report["comparison"][name] = {"without_return": distance(nonreturn.frame(0), nonreturn.frame(FRAMES-1)),
                                      "authored_return": distance(base.frame(0), base.frame(FRAMES-1))}
        visual = root/f"{name}-visual.mp4"
        report["renders"][name] = render(spec, assets, visual, decorator(size, args.font))
        (assets/"manifest.json").write_text(json.dumps(spec, indent=2))
        subprocess.run(["ffmpeg","-v","error","-n","-i",str(visual),"-i",str(mix),
                        "-map","0:v:0","-map","1:a:0","-c","copy","-movflags","+faststart",str(root/f"{name}.mp4")], check=True)
    report["final"] = inspect_dual(root/"horizontal.mp4", root/"vertical.mp4", FPS, FRAMES)
    (root/"report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
