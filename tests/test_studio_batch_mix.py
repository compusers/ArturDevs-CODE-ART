import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
import numpy as np
from studio.contract import resolve,sha256
from studio.media import ff,preflight
from studio.render import render
from studio.audio_mix import compose,RATE
from studio.batch import run,jobs
from studio.project import initialize
from studio.execution import RenderPaused

class MixTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
        p=self.p
        ff("-f","lavfi","-i","color=c=navy:s=160x90:r=30:d=3","-c:v","libx264","-pix_fmt","yuv420p",p/"clip.mp4")
        for name,freq,length in (("music.wav",220,3),("voice.wav",880,1)):
            with wave.open(str(p/name),"wb") as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(RATE)
                t=np.arange(RATE*length)/RATE
                f.writeframes((10000*np.sin(2*np.pi*freq*t)).astype("<i2").tobytes())
        self.tracks=[{"file":"music.wav","role":"music","start":0,"in":0,"out":3,"gain":.6},
                     {"file":"voice.wav","role":"voice","start":1,"in":0,"out":1,"fade_in":.05,"fade_out":.05}]
        self.spec={"schema":1,"profile":"academy","quality":"preview","formats":["horizontal","vertical"],"clips":[{"file":"clip.mp4","in":0,"out":3}],
                   "audio":{"mode":"mix","tracks":self.tracks,"ducking":True},"watermark":False,"covers":False}
    def tearDown(self):self.tmp.cleanup()
    def test_actual_mix_and_ducking(self):
        p=self.p; hashes={n:sha256(p/n) for n in ("music.wav","voice.wav")}
        plan=resolve(self.spec,p);preflight(plan,p)
        report=render(plan,p,p/"out")
        self.assertEqual(len({v["audio_hash"] for v in report.values()}),1)
        self.assertEqual({v["frames"] for v in report.values()},{90})
        compose({**plan["audio"],"ducking":False},p,90,p/"plain.m4a")
        def energy(path,second,freq):
            data=np.frombuffer(ff("-ss",second,"-i",path,"-t","0.2","-map","0:a:0","-ac",1,"-ar",RATE,"-f","f32le","-"),dtype="<f4")
            return abs(np.dot(data,np.exp(-2j*np.pi*freq*np.arange(len(data))/RATE)))/len(data)
        mixed=p/"out/horizontal.mp4";plain=p/"plain.m4a"
        self.assertLess(energy(mixed,1.4,220),energy(plain,1.4,220)*.8)
        self.assertGreater(energy(mixed,1.4,880),.04)
        self.assertGreater(energy(mixed,.3,220),.02)
        self.assertEqual({n:sha256(p/n) for n in hashes},hashes)
    def test_mix_validation_and_project(self):
        p=self.p
        spec=p/"mix.json";spec.write_text(json.dumps(self.spec))
        result=initialize(spec,p,p/"project")
        self.assertEqual(result["assets"],3)
        invalid={**self.spec,"audio":{"mode":"mix","tracks":[{**self.tracks[0],"start":1}]}}
        with self.assertRaises(ValueError):resolve(invalid,p)
        invalid={**self.spec,"audio":{"mode":"mix","tracks":[{**self.tracks[0],"out":2}],"ducking":True}}
        with self.assertRaises(ValueError):resolve(invalid,p)
    def test_source_range_checked(self):
        self.tracks[1]["out"]=1.5
        with self.assertRaises(ValueError):preflight(resolve(self.spec,self.p),self.p)

class BatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
        p=self.p
        ff("-f","lavfi","-i","color=c=blue:s=160x90:r=30:d=0.5","-c:v","libx264","-pix_fmt","yuv420p",p/"clip.mp4")
        spec={"schema":1,"profile":"academy","quality":"preview","formats":["horizontal"],"clips":[{"file":"clip.mp4","in":0,"out":.5}],"audio":{"mode":"silent"},"watermark":False,"covers":False}
        file=p/"spec.json";file.write_text(json.dumps(spec))
        for name in ("a","b"):initialize(file,p,p/name)
        self.manifest={"schema":1,"jobs":[{"id":"a","project":"a"},{"id":"b","project":"b"}]}
    def tearDown(self):self.tmp.cleanup()
    def test_real_batch_recovery(self):
        p=self.p
        from studio.project import run_project
        def interrupted(root,**options):
            if root.name=="b":raise RenderPaused("fixture")
            return run_project(root,**options)
        with patch("studio.batch.run_project",side_effect=interrupted):
            first=run(self.manifest,p,p/"journal")
        self.assertEqual(first["state"],"paused")
        self.assertEqual(first["jobs"]["a"]["state"],"complete")
        second=run(self.manifest,p,p/"journal")
        self.assertEqual(second["state"],"complete")
        self.assertEqual(second["jobs"]["a"]["signature"],first["jobs"]["a"]["signature"])
        self.assertTrue(Path(second["jobs"]["b"]["output"],"horizontal.mp4").is_file())
        with self.assertRaises(ValueError):run({"schema":1,"jobs":[self.manifest["jobs"][0]]},p,p/"journal")
    def test_batch_path_validation(self):
        with self.assertRaises(ValueError):jobs({"schema":1,"jobs":[{"id":"a","project":"../a"}]},self.p)
        with self.assertRaises(ValueError):jobs({"schema":1,"jobs":[{"id":"a","project":"a"},{"id":"b","project":"a"}]},self.p)
