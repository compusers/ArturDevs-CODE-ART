"""Regression tests for real segmented encoding, recovery, lyric alignment and branding."""
import copy,json,os,shutil,subprocess,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from studio.contract import resolve,sha256
from studio.media import ff
from studio.render import render
from studio.checkpoint import Checkpoints,cache_root,lock,signature,status
from studio.render import BRAND
from studio.segments import timeline
from studio.lyrics import align
from studio.branding import build,settings,RATIOS
from studio.captions import ass

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class RecoveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
        ff("-f","lavfi","-i","color=c=0x34506D:s=320x180:r=30:d=4","-c:v","libx264","-pix_fmt","yuv420p",cls.root/"clip.mp4")
        ff("-f","lavfi","-i","sine=f=220:r=48000:d=3.8",cls.root/"master.wav")
        (cls.root/"lyrics.txt").write_text("Café del sol\nHoy cantamos\nCafé del sol\n",encoding="utf-8")
        cls.transcript={"audio_sha256":sha256(cls.root/"master.wav"),"words":[
            {"text":text,"start":start,"end":end} for text,start,end in [
            ("cafe",.15,.35),("del",.36,.54),("sol",.55,.82),
            ("hoy",1.0,1.3),("cantamos",1.31,1.88),
            ("café",2.0,2.3),("del",2.31,2.52),("sol",2.53,3.1)]]}
        cls.report=align(cls.root/"master.wav",cls.root/"lyrics.txt",cls.transcript)
        (cls.root/"alignment.json").write_text(json.dumps(cls.report),encoding="utf-8")
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def spec(self):
        return {"schema":1,"profile":"music","quality":"preview","formats":["horizontal","vertical"],
            "clips":[{"file":"clip.mp4","in":0,"out":2},{"file":"clip.mp4","in":1,"out":3,"transition":.2}],
            "segment_seconds":1,"audio":{"mode":"master","file":"master.wav"},"caption_mode":"karaoke",
            "lyrics_alignment":{"file":"alignment.json","reviewed":True},"watermark":True,"covers":True}
    def test_alignment_repeat_and_accents(self):
        self.assertEqual(self.report["unresolved"],[])
        self.assertEqual([c["start"] for c in self.report["cues"]],[.15,1.,2.])
        self.assertEqual(self.report["cues"][0]["words"][0]["text"],"Café")
        self.assertTrue(self.report["review_required"])
    def test_alignment_unmatched_not_interpolated(self):
        draft=copy.deepcopy(self.transcript);draft["words"].pop(4)
        r=align(self.root/"master.wav",self.root/"lyrics.txt",draft)
        self.assertTrue(r["unresolved"]);self.assertEqual(len(r["cues"]),2)
    def test_wrong_audio_hash(self):
        draft=copy.deepcopy(self.transcript);draft["audio_sha256"]="0"*64
        with self.assertRaises(ValueError):align(self.root/"master.wav",self.root/"lyrics.txt",draft)
    def test_review_and_caption_modes(self):
        p=self.spec();p["lyrics_alignment"]["reviewed"]=False
        with self.assertRaises(ValueError):resolve(p,self.root)
        p["caption_mode"]="off";self.assertEqual(resolve(p,self.root)["captions"],[])
        p["caption_mode"]="phrase";p["lyrics_alignment"]["reviewed"]=True
        self.assertTrue(all("words" not in c for c in resolve(p,self.root)["captions"]))
        p["caption_mode"]="karaoke";del p["lyrics_alignment"]
        with self.assertRaises(ValueError):resolve(p,self.root)
    def test_timeline_exact(self):
        plan=resolve(self.spec(),self.root);pieces=timeline(plan["clips"],30)
        self.assertEqual(sum(p["frames"] for p in pieces),114)
        self.assertEqual(sum(p["kind"]=="transition" for p in pieces),1)
        self.assertEqual([p["start"] for p in pieces],[sum(q["frames"] for q in pieces[:i]) for i in range(len(pieces))])
    def test_watermark_measures_visible_area(self):
        from PIL import Image
        for name,size in (("horizontal",(1920,1080)),("vertical",(1080,1920))):
            path=self.root/(name+"-brand.png")
            r=build(BRAND,self.root,name,size,settings({}),path)
            self.assertEqual(r["visible_width"],round(size[0]*RATIOS[name]))
            with Image.open(path) as im:self.assertGreater(im.getchannel("A").getbbox()[2],size[0]*.12)
    def test_lock(self):
        folder=self.root/"locktest"
        with lock(folder):
            with self.assertRaises(ValueError):
                with lock(folder):pass
    def test_render_interrupted_corrupt_and_resumed(self):
        from studio.segments import render_piece
        plan=resolve(self.spec(),self.root);out=self.root/"recovered";counter=0
        def interrupt(*args,**kwargs):
            nonlocal counter
            counter+=1
            if counter==3:raise KeyboardInterrupt("synthetic interruption")
            return render_piece(*args,**kwargs)
        with patch("studio.segments.render_piece",side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):render(plan,self.root,out)
        self.assertFalse(out.exists())
        cache=cache_root(out);key=signature(plan,__import__("studio.media",fromlist=["preflight"]).preflight(plan,self.root),BRAND)
        initial=status(cache,key);self.assertGreaterEqual(initial["valid"],5)
        # Corruption must invalidate a completed segment even if its filename is unchanged.
        damaged=cache/key/"horizontal-segment-0001.mp4";damaged.write_bytes(b"bad")
        self.assertEqual(status(cache,key)["valid"],initial["valid"]-1)
        result=render(plan,self.root,out)
        self.assertEqual(len({r["audio_hash"] for r in result.values()}),1)
        self.assertEqual({r["frames"] for r in result.values()},{114})
        report=json.loads((out/"render-report.json").read_text())
        self.assertGreaterEqual(report["checkpoint"]["reused"],initial["valid"]-1)
        self.assertTrue((out/"captions-vertical.ass").is_file())
        self.assertEqual(status(cache,key)["state"],"complete")
    def test_caption_off_no_sidecar(self):
        p=self.spec();p.update(formats=["horizontal"],caption_mode="off",watermark=False)
        out=self.root/"off";render(resolve(p,self.root),self.root,out)
        self.assertFalse((out/"captions.srt").exists())
        self.assertFalse((out/"captions-horizontal.ass").exists())
    def test_changed_signature(self):
        p=self.spec();from studio.media import preflight
        a=resolve(p,self.root);p["watermark"]=False;b=resolve(p,self.root)
        self.assertNotEqual(signature(a,preflight(a,self.root),BRAND),signature(b,preflight(b,self.root),BRAND))
    def test_full_hd_real_render_and_karaoke_color(self):
        p=self.spec();p["quality"]="full-hd"
        out=self.root/"full-hd";r=render(resolve(p,self.root),self.root,out)
        self.assertEqual(r["horizontal"]["size"],(1920,1080));self.assertEqual(r["vertical"]["size"],(1080,1920))
        self.assertEqual(r["horizontal"]["audio_hash"],r["vertical"]["audio_hash"])
        # At 0.6s and 1.5s, including across a segment boundary, actual yellow karaoke pixels must exist.
        from PIL import Image
        import numpy as np
        for name in ("horizontal","vertical"):
            for t in (.6,1.5,2.75):
                f=self.root/f"{name}-{t}.png"
                ff("-ss",str(t),"-i",out/f"{name}.mp4","-frames:v","1",f)
                with Image.open(f) as im:
                    rgb=np.asarray(im.convert("RGB"));crop=rgb[int(rgb.shape[0]*.6):]
                    yellow=(crop[:,:,0]>180)&(crop[:,:,1]>150)&(crop[:,:,2]<110)
                    self.assertGreater(int(yellow.sum()),50)
        if os.environ.get("STUDIO_QA_DIR"):
            q=Path(os.environ["STUDIO_QA_DIR"]);q.mkdir(parents=True,exist_ok=True)
            shutil.copytree(out,q/"full-hd",dirs_exist_ok=True)
            for name in ("horizontal","vertical"):
                shutil.copyfile(self.root/f"{name}-1.5.png",q/f"{name}-karaoke.png")

if __name__=="__main__":unittest.main()
