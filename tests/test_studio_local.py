"""Native local guide, strict provenance and frame clock regressions."""
import json
import shutil
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np
from studio.acoustic_guide import measure, validate_guide
from studio.concat_clock import write_listing
from studio.contract import resolve, sha256
from studio.karaoke import finalize, make_draft, editor_html
from studio.local_karaoke import prepare
from studio.media import ff, probe, stream, verify
from studio.render import render, single_pass_eligible


def pulses():
    t = np.arange(32000) / 16000
    return (.5 * np.sin(2*np.pi*800*t) * (((t>=.4)&(t<.6))|((t>=1.2)&(t<1.4)))).astype(np.float32)


class AcousticTests(unittest.TestCase):
    def test_silence_has_no_events_or_activity(self):
        result=measure(np.zeros(32000,dtype=np.float32))
        self.assertEqual(result["events"],[])
        self.assertEqual(result["signal_activity"],[])
        self.assertEqual(result["rms_dbfs"],[-100]*10)
    def test_detect_measured_pulse_boundaries(self):
        result=measure(pulses())
        events=[x["time"] for x in result["events"]]
        self.assertTrue(any(abs(t-.4)<=.05 for t in events),events)
        self.assertTrue(any(abs(t-1.2)<=.05 for t in events),events)
        self.assertEqual(len(result["signal_activity"]),2)
        self.assertTrue(all(0<=x<=2 for x in events))
    def test_invalid_signal(self):
        for pcm in (np.zeros(20),np.full(1000,np.nan),np.zeros((1000,2))):
            with self.assertRaises(ValueError):measure(pcm)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class LocalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name);self.audio=self.root/"master.wav";self.lyrics=self.root/"lyrics.txt"
        with wave.open(str(self.audio),"wb") as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000)
            f.writeframes((pulses()*32767).astype("<i2").tobytes())
        self.lyrics.write_text("Hola mundo\nHola mundo",encoding="utf-8")
        self.cache=self.root/"cache"
    def tearDown(self):self.tmp.cleanup()
    def test_missing_model_guide_and_review_gate(self):
        with patch("studio.local_karaoke.command",side_effect=AssertionError("unexpected model invocation")):
            d=prepare(self.audio,self.lyrics,self.cache)
        self.assertEqual(d["local_preparation"]["backend"],"acoustic-guide-only")
        self.assertFalse(d["local_preparation"]["alignment_performed"])
        self.assertFalse(d["local_preparation"]["provider_calls"])
        self.assertTrue(d["acoustic_guide"]["events"])
        self.assertTrue(all(w["start"] is None and w["end"] is None and w["source"]=="unmarked" for l in d["lines"] for w in l["words"]))
        for line in d["lines"]:line["reviewed"]=True
        with self.assertRaisesRegex(ValueError,"need timing/review"):finalize(self.audio,self.lyrics,d)
        # Even if someone assigns times from events, unverified provenance fails.
        for i,w in enumerate(w for line in d["lines"] for w in line["words"]):
            w.update(start=i*.2,end=i*.2+.1,source="acoustic")
        with self.assertRaisesRegex(ValueError,"need timing/review"):finalize(self.audio,self.lyrics,d)
    def test_cache_reuse_and_corruption(self):
        a=prepare(self.audio,self.lyrics,self.cache)
        b=prepare(self.audio,self.lyrics,self.cache)
        self.assertEqual(a["acoustic_guide"],b["acoustic_guide"])
        self.assertEqual(b["local_preparation"]["guide_checkpoint"]["reused"],1)
        key=b["local_preparation"]["guide_checkpoint"]["signature"]
        (self.cache/key/"guide.json").write_bytes(b"invalid")
        c=prepare(self.audio,self.lyrics,self.cache)
        self.assertEqual(c["local_preparation"]["guide_checkpoint"]["built"],1)
        self.assertEqual(a["acoustic_guide"],c["acoustic_guide"])
    def test_guide_bound_to_audio_and_editor(self):
        d=prepare(self.audio,self.lyrics,self.cache)
        p=self.root/"editor.html";editor_html(self.audio,self.lyrics,d,p)
        self.assertIn("Evento siguiente",p.read_text())
        d["acoustic_guide"]["audio_sha256"]="0"*64
        with self.assertRaises(ValueError):editor_html(self.audio,self.lyrics,d,self.root/"wrong.html")
    def test_unsupported_pronunciation_does_not_discard_signal(self):
        self.lyrics.write_text("abc12",encoding="utf-8")
        d=prepare(self.audio,self.lyrics,self.cache)
        self.assertFalse(d["local_preparation"]["lexical_preflight"]["ready"])
        self.assertTrue(d["acoustic_guide"]["events"])
    def test_ready_backend_failure_is_not_silently_downgraded(self):
        with patch("studio.local_karaoke.readiness",return_value={"ready_to_attempt":True}),patch(
                "studio.local_karaoke.command",side_effect=RuntimeError("model failure")):
            with self.assertRaisesRegex(RuntimeError,"model failure"):
                prepare(self.audio,self.lyrics,self.cache,model_dir=self.root)
        self.assertTrue(list(self.cache.glob("*/guide.json")))


class ClockTests(unittest.TestCase):
    def test_round_cumulative_boundaries(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"join.txt"
            self.assertEqual(write_listing(p,[("cut.mp4",7)]*32),224)
            micros=[round(float(line.split()[1])*1e6) for line in p.read_text().splitlines() if line.startswith("duration")]
            self.assertEqual(sum(micros),round(224/30*1e6))
            self.assertNotEqual(sum(micros),round(7/30*1e6)*32)
            with self.assertRaises(ValueError):write_listing(p,[("bad'file.mp4",7)])


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class NativeRenderTests(unittest.TestCase):
    def test_actual_concat_many_fractional_cuts(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clip=p/"cut.mp4";out=p/"joined.mp4";listing=p/"join.txt"
            ff("-f","lavfi","-i","testsrc2=s=160x90:r=30","-frames:v",7,"-c:v","libx264",
               "-pix_fmt","yuv420p","-video_track_timescale","90000",clip)
            write_listing(listing,[(clip,7)]*32)
            ff("-f","concat","-safe","1","-i",listing,"-c","copy","-video_track_timescale","90000",out,cwd=p)
            result=verify(out,(160,90),224,False)
            self.assertTrue(result["decoded"])
    def test_single_pass_native_dual_with_rotation_and_brand(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clip=p/"original.mp4";rot=p/"rotated.mp4";out=p/"delivery"
            ff("-f","lavfi","-i","testsrc2=s=160x90:r=30:d=1","-c:v","libx264","-pix_fmt","yuv420p",clip)
            ff("-display_rotation","90","-i",clip,"-c","copy",rot)
            self.assertTrue(stream(probe(rot),"video").get("side_data_list"))
            ff("-f","lavfi","-i","sine=f=440:r=48000:d=1","-c:a","pcm_s16le",p/"master.wav")
            spec={"schema":1,"profile":"music","quality":"preview","formats":["horizontal","vertical"],
                  "clips":[{"file":"rotated.mp4","in":0,"out":.4},{"file":"original.mp4","in":0,"out":.6}],
                  "audio":{"mode":"master","file":"master.wav"},"caption_mode":"off","covers":False,"watermark":True}
            plan=resolve(spec,p)
            self.assertTrue(single_pass_eligible(plan))
            self.assertFalse(single_pass_eligible({**plan,"captions":[{"text":"keep two pass"}]}))
            self.assertFalse(single_pass_eligible({**plan,"segment_frames":10}))
            result=render(plan,p,out)
            self.assertEqual({r["frames"] for r in result.values()},{30})
            self.assertEqual(len({r["audio_hash"] for r in result.values()}),1)
            report=json.loads((out/"render-report.json").read_text())
            self.assertEqual(report["checkpoint"]["render_path"],"single-pass")
            self.assertFalse(list(p.glob(".delivery.studio-work/*/*-source-*.mp4")))
