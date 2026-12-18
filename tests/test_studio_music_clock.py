import json,tempfile,unittest
from pathlib import Path
from studio.contract import resolve,sha256
from studio.media import ff,preflight
from studio.music_clock import allocate,reclock
from studio.render import render

class MusicClockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        ff("-f","lavfi","-i","testsrc2=s=160x90:r=30:d=3","-c:v","libx264",cls.root/"clip.mp4")
        for name,duration,freq in (("first",2,220),("second",2,440),("long",3,330)):
            ff("-f","lavfi","-i",f"sine=f={freq}:r=48000:d={duration}",cls.root/(name+".wav"))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def spec(self):
        return {"schema":1,"profile":"music","quality":"preview","formats":["horizontal"],
                "clips":[{"file":"clip.mp4","in":0,"out":2}],"audio":{"mode":"master","file":"first.wav"},
                "caption_mode":"off","watermark":False,"covers":False,"segment_seconds":1}
    def test_reclock_exact_review_and_hash(self):
        draft,report=reclock(self.spec(),self.root,"long.wav","karaoke")
        self.assertEqual(draft["music_revision"]["target_frames"],90)
        self.assertTrue(report["lyrics_required"])
        with self.assertRaisesRegex(ValueError,"review retimed"):resolve(draft,self.root)
        draft["music_revision"]["reviewed"]=True
        with self.assertRaisesRegex(ValueError,"karaoke"):resolve(draft,self.root)
        draft["caption_mode"]="off"
        p=resolve(draft,self.root);self.assertEqual(p["frames"],90)
        preflight(p,self.root)
        draft["audio"]["file"]="second.wav"
        with self.assertRaisesRegex(ValueError,"another master"):resolve(draft,self.root)
    def test_allocate(self):
        self.assertEqual(sum(allocate([17,18,22],93)),93)
    def test_audio_change_reuses_visuals(self):
        root=self.root;cache=root/"reuse-check"
        p=self.spec();a=render(resolve(p,root),root,root/"first-out",cache)
        p["audio"]["file"]="second.wav"
        b=render(resolve(p,root),root,root/"second-out",cache)
        self.assertNotEqual(a["horizontal"]["audio_hash"],b["horizontal"]["audio_hash"])
        report=json.loads((root/"second-out"/"render-report.json").read_text())
        self.assertGreaterEqual(report["checkpoint"]["dependency_reused"],3)
        self.assertEqual(a["horizontal"]["frames"],b["horizontal"]["frames"])
