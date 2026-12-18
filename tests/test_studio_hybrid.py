"""Integrity, ambiguity and offline integration regressions; no neural inference."""
import itertools
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
from studio.asr_backend import verify_model, transcribe, readiness
from studio.hybrid_alignment import unique_mapping, combine
from studio.contract import sha256, resolve
from studio.local_karaoke import prepare
from studio.karaoke import make_draft, finalize
from studio.academy import validate
from studio.media import ff
from studio.render import render

class MappingTests(unittest.TestCase):
    def test_repeated_omission(self):
        self.assertEqual(unique_mapping(["hola","hola"],["hola"])[0],{})
    def test_full_repeat(self):
        self.assertEqual(unique_mapping(["hola","hola"],["hola","hola"])[0],{0:0,1:1})
    def test_accent_and_extra_word(self):
        self.assertEqual(unique_mapping(["café","mundo"],["Cafe","extra","mundo"])[0],{0:0,1:2})
    def test_exhaustive_small_sequences(self):
        def paths(a,b):
            matches=[]
            for n in range(min(len(a),len(b))+1):
                for left in itertools.combinations(range(len(a)),n):
                    for right in itertools.combinations(range(len(b)),n):
                        if [a[i] for i in left]==[b[j] for j in right]:matches.append(set(zip(left,right)))
            longest=max(map(len,matches))
            return dict(set.intersection(*(p for p in matches if len(p)==longest)))
        seq=[x for n in range(4) for x in itertools.product(("a","b"),repeat=n)]
        for a in seq:
            for b in seq:self.assertEqual(unique_mapping(a,b)[0],paths(a,b),(a,b))

class HybridTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.audio=self.root/"test.wav";self.lyrics=self.root/"lyrics.txt";self.lyrics.write_text("Hola mundo")
        with wave.open(str(self.audio),"wb") as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(b"\0"*64000)
        self.obs={"audio_sha256":sha256(self.audio),"words":[{"text":"hola","start":.2,"end":.5},{"text":"mundo","start":.6,"end":.9}]}
        self.model=self.root/"model";self.model.mkdir()
        for n in ("model.bin","config.json","tokenizer.json"):(self.model/n).write_bytes(b"test")
        self.manifest=self.root/"manifest.json"
        self.manifest.write_text(json.dumps({"schema":1,"files":{p.name:sha256(p) for p in self.model.iterdir()}}))
    def tearDown(self):self.tmp.cleanup()
    def draft(self):return make_draft(self.audio,self.lyrics)
    def words(self,d):return d["lines"][0]["words"]
    def test_import_and_review_gate(self):
        p=self.root/"transcript.json";p.write_text(json.dumps(self.obs))
        d=prepare(self.audio,self.lyrics,self.root/"cache",transcript=p)
        self.assertEqual(d["local_preparation"]["backend"],"observed-transcript")
        self.assertEqual(d["hybrid_alignment"]["counts"]["observed"],2)
        self.assertEqual(self.words(d)[0]["start"],.2)
        with self.assertRaises(ValueError):finalize(self.audio,self.lyrics,d)
    def test_digest_binding(self):
        self.obs["audio_sha256"]="0"*64
        with self.assertRaises(ValueError):combine(self.draft(),self.audio,self.obs,{"events":[]})
    def test_acoustic_advisory_not_retiming(self):
        d=combine(self.draft(),self.audio,self.obs,{"events":[{"time":.24}]})
        self.assertEqual(self.words(d)[0]["start"],.2)
        self.assertTrue(self.words(d)[0]["acoustic_advisory"]["advisory_only"])
    def test_crosscheck_agreement_and_conflict(self):
        d=self.draft();w=self.words(d)
        w[0].update(start=.22,end=.51,source="phonetic",confidence=.9,phone_coverage=1)
        w[1].update(start=1.2,end=1.5,source="phonetic",confidence=.9,phone_coverage=1)
        combine(d,self.audio,self.obs,{"events":[]},phonetic=True)
        self.assertEqual(w[0]["start"],.2);self.assertIsNone(w[1]["start"])
        self.assertEqual(d["hybrid_alignment"]["counts"]["conflict"],1)
        self.assertEqual(d["hybrid_alignment"]["counts"]["agreement"],1)
    def test_manifest(self):
        self.assertTrue(verify_model(self.model,self.manifest))
        (self.model/"model.bin").write_bytes(b"changed")
        with self.assertRaises(ValueError):verify_model(self.model,self.manifest)
    def test_manifest_inventory(self):
        (self.model/"extra.txt").write_text("extra")
        with self.assertRaises(ValueError):verify_model(self.model,self.manifest)
    def test_manifest_symlink(self):
        p=self.model/"model.bin";p.unlink();p.symlink_to(self.model/"config.json")
        with self.assertRaises(ValueError):verify_model(self.model,self.manifest)
    def test_no_config_no_network(self):
        self.assertFalse(readiness()["ready_to_attempt"])
        self.assertFalse(readiness()["network"])
    def test_asr_timeout_is_resumable(self):
        from studio.execution import CommandTimeout,RenderPaused
        state={"ready_to_attempt":True,"model_signature":verify_model(self.model,self.manifest),"runtime_version":"fixture"}
        with patch("studio.asr_backend.readiness",return_value=state),patch("studio.asr_backend.command",side_effect=CommandTimeout("timed out")):
            with self.assertRaises(RenderPaused):transcribe(self.audio,self.model,self.manifest,self.root/"cache",budget_seconds=1)
        journal=next((self.root/"cache").glob("*/state.json"))
        self.assertEqual(json.loads(journal.read_text())["state"],"paused")
    def test_asr_checkpoint_reuse_and_repair(self):
        state={"ready_to_attempt":True,"model_signature":verify_model(self.model,self.manifest),"runtime_version":"fixture"}
        with patch("studio.asr_backend.readiness",return_value=state),patch("studio.asr_backend.command",return_value=json.dumps(self.obs)) as worker:
            a,stats=transcribe(self.audio,self.model,self.manifest,self.root/"cache")
            b,reused=transcribe(self.audio,self.model,self.manifest,self.root/"cache")
            self.assertEqual(a,b);self.assertEqual(reused["reused"],1);self.assertEqual(worker.call_count,1)
            (self.root/"cache"/stats["signature"]/"transcript.json").write_text("corrupt")
            c,repaired=transcribe(self.audio,self.model,self.manifest,self.root/"cache")
            self.assertEqual(c,a);self.assertEqual(repaired["built"],1)

class AcademyTests(unittest.TestCase):
    def test_delivery_contract(self):
        self.assertEqual(validate({"title":"Lección"},2)["caption_delivery"],"burned")
        with self.assertRaises(ValueError):validate({"title":"Lección","caption_delivery":"unknown"},2)
    def test_player_captions_real_render(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);ff("-f","lavfi","-i","color=c=blue:s=160x90:r=30:d=1","-c:v","libx264","-pix_fmt","yuv420p",p/"clip.mp4")
            spec={"schema":1,"profile":"academy","quality":"preview","formats":["horizontal"],"clips":[{"file":"clip.mp4","in":0,"out":1}],"audio":{"mode":"silent"},"watermark":False,"covers":False,
                  "academy":{"title":"Lección","caption_delivery":"player"},
                  "captions":[{"start":.1,"end":.9,"text":"Hola mundo","words":[{"time":.1,"end":.4,"text":"Hola"},{"time":.5,"end":.9,"text":"mundo"}]}]}
            for name in ("player","burned","off"):
                spec["academy"]["caption_delivery"]="player" if name=="player" else "burned"
                if name=="off":spec["caption_mode"]="off"
                render(resolve(spec,p),p,p/name)
            self.assertTrue((p/"player/captions.vtt").is_file())
            self.assertTrue((p/"player/captions-horizontal.ass").is_file())
            self.assertTrue((p/"player/lesson-transcript.js").is_file())
            data=json.loads((p/"player/lesson-data.js").read_text().split(" = ",1)[1].rstrip(";\n"))
            self.assertEqual(data["transcript"][0]["words"][0]["end"],.4)
            def frame_hash(name):
                import subprocess
                return subprocess.check_output(["ffmpeg","-v","error","-i",str(p/name/"horizontal.mp4"),"-map","0:v","-f","hash","-"])
            self.assertEqual(frame_hash("player"),frame_hash("off"))
            self.assertNotEqual(frame_hash("player"),frame_hash("burned"))
