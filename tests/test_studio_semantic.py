import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from studio.contract import resolve
from studio.semantic_motion import resolve_events,title_motion,overlay_position
from studio.media import ff
from studio.render import render

class SemanticTest(unittest.TestCase):
    def test_word_anchor_requires_explicit_end(self):
        item={"id":"title","anchor":{"cue":0,"word":0},"duration":1,"kind":"title","text":"Concepto"}
        with self.assertRaises(ValueError):resolve_events([item],[{"words":[{"time":.2}]}],90)
        events=resolve_events([item],[{"words":[{"time":.21,"end":.3}]}],90)
        self.assertEqual(events[0]["start_frame"],7)
    def test_conflict_and_injection(self):
        item={"id":"a","start":0,"duration":1,"kind":"callout","text":r"{\pos(1,2)}"}
        with self.assertRaises(ValueError):resolve_events([item,dict(item,id="b",start=.5)],[],90)
        rendered=title_motion(resolve_events([item],[],90),(640,360))
        self.assertNotIn(r"{\pos(1,2)}",rendered)
    def test_counter_final_value(self):
        event={"id":"count","start":0,"duration":.4,"kind":"metric","text":"Puntos","target":25,"unit":"%"}
        data=title_motion(resolve_events([event],[],60),(640,360))
        self.assertIn("Puntos · 0%",data);self.assertIn("Puntos · 25%",data)
    def test_music_reclock_does_not_reuse_scene_clock(self):
        from studio.music_clock import reclock
        with self.assertRaisesRegex(ValueError,"re-authoring"):
            reclock({"profile":"music","scene_events":[{"start":0}]},Path("."),"master.wav","off")
    def test_real_animated_render(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            ff("-f","lavfi","-i","color=c=navy:s=320x180:r=30:d=2.2","-c:v","libx264","-pix_fmt","yuv420p",p/"base.mp4")
            Image.new("RGBA",(50,50),(0,255,0,255)).save(p/"overlay.png")
            spec={"schema":1,"profile":"academy","quality":"preview","formats":["horizontal","vertical"],
                  "clips":[{"file":"base.mp4","in":0,"out":2.2,"overlays":[{"file":"overlay.png","start":0,"end":2.2,"width":.15,"x":.1,"y":.7,"motion":{"x":.8,"y":.7,"ease":"smooth"}}]}],"audio":{"mode":"silent"},"watermark":False,"covers":False,"segment_seconds":1,
                  "scene_events":[{"id":"title","start":.5,"duration":1.4,"kind":"title","text":"CONCEPTO","animation":"slide"}]}
            report=render(resolve(spec,p),p,p/"out")
            self.assertEqual({v["frames"] for v in report.values()},{66})
            def frame(t):
                raw=ff("-ss",t,"-i",p/"out/horizontal.mp4","-frames:v",1,"-f","rawvideo","-pix_fmt","rgb24","-")
                return np.frombuffer(raw,dtype=np.uint8).reshape(360,640,3)
            def green_x(frame):
                y,x=np.where((frame[:,:,1]>160)&(frame[:,:,0]<80)&(frame[:,:,2]<80))
                return float(x.mean())
            a,b,c=frame(.2),frame(1.2),frame(2.0)
            self.assertLess(green_x(a),green_x(b));self.assertLess(green_x(b),green_x(c))
            self.assertGreater(np.count_nonzero(b[:150,:,0]>160),100)
            self.assertLess(np.count_nonzero(a[:150,:,0]>160),10)
            self.assertLess(np.count_nonzero(c[:150,:,0]>160),10)
