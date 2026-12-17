"""Studio contract, media pipeline and portable Academy tests."""
import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from studio.contract import resolve
from studio.media import ff, preflight
from studio.render import render
from studio.academy import validate
from studio.color import GRADES, filters
from studio.captions import srt, ass

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class StudioTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.tmp.name)
        ff("-f","lavfi","-i","testsrc2=s=320x180:r=30:d=2","-f","lavfi","-i","sine=f=500:r=48000:d=2",
           "-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-c:a","aac",cls.root/"a.mp4")
        ff("-f","lavfi","-i","testsrc=s=180x320:r=30:d=2","-c:v","libx264","-threads","2","-pix_fmt","yuv420p",cls.root/"b.mp4")
        ff("-f","lavfi","-i","sine=f=300:r=48000:d=1.8",cls.root/"music.wav")
        from PIL import Image
        Image.new("RGBA",(40,30),(30,180,200,160)).save(cls.root/"graphic.png")
        (cls.root/"identity.cube").write_text("LUT_3D_SIZE 2\n0 0 0\n1 0 0\n0 1 0\n1 1 0\n0 0 1\n1 0 1\n0 1 1\n1 1 1\n")
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def spec(self):
        return {"schema":1,"profile":"music","quality":"preview","formats":["horizontal","vertical","square"],
                "clips":[{"file":"a.mp4","in":0,"out":1},{"file":"b.mp4","in":0,"out":1,"transition":.2}],
                "audio":{"mode":"master","file":"music.wav"},"watermark":False,"covers":False}
    def test_clock(self):
        p=resolve(self.spec(),self.root);self.assertEqual(p["frames"],54)
    def test_outside(self):
        p=self.spec();p["clips"][0]["file"]="../a.mp4"
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_unsupported_mode(self):
        p=self.spec();p["audio"]["mode"]="remote"
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_unknown(self):
        p=self.spec();p["shell"]="command"
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_range(self):
        p=self.spec();p["clips"][0]["out"]=4
        with self.assertRaises(ValueError): preflight(resolve(p,self.root),self.root)
    def test_master_mismatch(self):
        p=self.spec();p["clips"][1]["transition"]=0
        with self.assertRaises(ValueError): preflight(resolve(p,self.root),self.root)
    def test_master_preserve(self):
        p=self.spec();p["audio"]["normalize"]=True
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_bad_transition(self):
        p=self.spec();p["clips"][0]["transition"]=.5
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_bad_caption(self):
        p=self.spec();p["captions"]=[{"start":0,"end":3,"text":"bad"}]
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_bad_color(self):
        p=self.spec();p["clips"][0]["color"]="filter injection"
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_bad_focus(self):
        p=self.spec();p["clips"][0]["focus"]={"vertical":[1,2]}
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_bad_blur(self):
        p=self.spec();p["clips"][0]["blur"]={"vertical":[.8,.1,.5,.5]}
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_safe_captions(self):
        self.assertNotIn("<script",srt([{"start":0,"end":1,"text":"<script>{bad}"}]))
    def test_word_cues(self):
        p=self.spec();p["captions"]=[{"start":.1,"end":1.1,"text":"Prueba musical","words":[{"time":.1,"text":"Prueba"},{"time":.55,"text":"musical"}]}]
        cue=resolve(p,self.root)["captions"]
        self.assertIn(r"{\k45}Prueba",ass(cue))
        p["captions"][0]["words"][1]["text"]="otra"
        with self.assertRaises(ValueError): resolve(p,self.root)
    def test_presets(self):
        for name in GRADES:
            self.assertEqual(filters(name,0),filters("natural",1))
    def test_academy_validation(self):
        with self.assertRaises(ValueError): validate({"title":"Test","questions":[{"time":1,"prompt":"Q","options":["a","b"],"correct":2,"feedback":"X"}]},2)
    def test_dual_square_actual_render(self):
        p=self.spec();p["captions"]=[{"start":.1,"end":1.6,"text":"Letra de prueba","words":[{"time":.1,"text":"Letra"},{"time":.5,"text":"de"},{"time":.8,"text":"prueba"}]}]
        p["watermark"]=True;p["covers"]=True
        original=hashlib.sha256((self.root/"a.mp4").read_bytes()).hexdigest()
        results=render(resolve(p,self.root),self.root,self.root/"music-out")
        self.assertEqual({x["frames"] for x in results.values()},{54})
        self.assertEqual(len({x["audio_hash"] for x in results.values()}),1)
        self.assertTrue((self.root/"music-out/horizontal.jpg").exists())
        self.assertEqual(hashlib.sha256((self.root/"a.mp4").read_bytes()).hexdigest(),original)
        with self.assertRaises(ValueError):render(resolve(p,self.root),self.root,self.root/"music-out")
    def test_academy_effects(self):
        p=self.spec();p.update(profile="academy",formats=["horizontal"],audio={"mode":"source","denoise":True,"normalize":True})
        p["clips"][0].update(lut="identity.cube",blur={"horizontal":[.05,.05,.2,.25]},overlays=[{"file":"graphic.png","start":0,"end":.7,"width":.3,"x":.5,"y":.2}])
        p["clips"][1].update(transition_kind="wipeleft",speed=2,out=1.6)
        p["academy"]={"title":"Lección","chapters":[{"time":0,"title":"Inicio"}],"questions":[{"time":.3,"prompt":"<script> Pregunta","options":["A","B"],"correct":1,"feedback":"Correcto"}]}
        results=render(resolve(p,self.root),self.root,self.root/"academy-out")
        self.assertTrue(results["horizontal"]["decoded"])
        self.assertNotIn("<script>",(self.root/"academy-out/lesson-data.js").read_text())
    def test_silent_mixed_transitions(self):
        p=self.spec();p.update(formats=["square"],audio={"mode":"silent"})
        p["clips"].insert(1,{"file":"a.mp4","in":.3,"out":1.3})
        r=render(resolve(p,self.root),self.root,self.root/"silent-out")
        self.assertEqual(r["square"]["audio_hash"],"")
        self.assertEqual(r["square"]["frames"],84)
    def test_rhythm_candidate(self):
        import wave
        import numpy as np
        from studio.analysis import rhythm
        sr=16000; samples=np.zeros(8*sr)
        for i in range(1,16):
            a=i*sr//2;n=640
            samples[a:a+n]=.6*np.exp(-np.arange(n)/150)*np.sin(np.arange(n)*2*np.pi*500/sr)
        p=self.root/"pulses.wav"
        with wave.open(str(p),"wb") as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((samples*32767).astype("<i2").tobytes())
        r=rhythm(p)
        self.assertAlmostEqual(r["tempo_candidates"][0]["bpm"],120,delta=2)
        self.assertGreaterEqual(len(r["onset_candidates"]),14)
    def test_plain_cut(self):
        p=self.spec();p.update(formats=["horizontal"],audio={"mode":"source"})
        p["clips"][1]["transition"]=0
        r=render(resolve(p,self.root),self.root,self.root/"cut-out")
        self.assertEqual(r["horizontal"]["frames"],60)

if __name__=="__main__":unittest.main()
