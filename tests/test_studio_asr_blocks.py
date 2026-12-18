import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from studio.audio_focus import RATE, write_wave, decode, prepare
from studio.asr_chunks import windows, owned, merge, transcribe_blocks
from studio.alignment_metrics import evaluate
from studio.contract import sha256
from studio.execution import CommandTimeout, RenderPaused

class ASRBlocksTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.audio=self.root/"source.wav"
        t=np.arange(12*RATE)/RATE
        self.pcm=(3000*np.sin(2*np.pi*220*t)+3000*np.sin(2*np.pi*6000*t)).astype("<i2")
        write_wave(self.audio,self.pcm)
    def tearDown(self):
        self.tmp.cleanup()
    def test_focus_preserves_clock_and_master(self):
        original=sha256(self.audio)
        result=prepare(self.audio,self.root/"focused.wav")
        self.assertEqual(result["samples"],12*RATE)
        self.assertEqual(sha256(self.audio),original)
        self.assertFalse(result["neural_separation"])
        self.assertLess(result["focused_dbfs"],result["raw_dbfs"])
        self.assertEqual(len(decode(self.root/"focused.wav")),12*RATE)
    def test_windows_and_ownership(self):
        ranges=windows(12*RATE,10)
        self.assertEqual(len(ranges),2)
        w={"text":"hola","start":.5,"end":1}
        self.assertEqual(owned([w],ranges[1]),[])
        self.assertAlmostEqual(owned([dict(w,start=1.2,end=1.5)],ranges[1])[0]["start"],10.2)
    def test_conflicting_boundaries_discarded(self):
        w=lambda s,e:{"text":"hola","start":s,"end":e}
        words,conflicts=merge([[w(0,1),w(2,3)],[w(.8,1.2)]])
        self.assertEqual(conflicts,2);self.assertEqual(words,[w(2,3)])
    def test_chunk_resume(self):
        ready={"ready_to_attempt":True,"model_signature":"fixture","runtime_version":"fixture"}
        word={"text":"hola","start":1,"end":2}
        second={"text":"mundo","start":10,"end":11}
        opts=(self.audio,self.root,self.root,self.root/"cache")
        with patch("studio.asr_chunks.readiness",return_value=ready),patch("studio.asr_chunks.verify_model",return_value="fixture"),patch("studio.asr_chunks.build_chunk",side_effect=[[word],CommandTimeout("fixture")]):
            with self.assertRaises(RenderPaused):transcribe_blocks(*opts,seconds=10)
        with patch("studio.asr_chunks.readiness",return_value=ready),patch("studio.asr_chunks.verify_model",return_value="fixture"),patch("studio.asr_chunks.build_chunk",return_value=[second]) as mock:
            result,stats=transcribe_blocks(*opts,seconds=10)
            self.assertEqual(mock.call_count,1)
            self.assertEqual(stats["reused"],1)
            self.assertEqual(result["words"],[word,second])
    def test_reference_metrics(self):
        a={"audio_sha256":sha256(self.audio),"reviewed":True,"words":[{"text":"hola","start":1,"end":2},{"text":"mundo","start":3,"end":4}]}
        b={"audio_sha256":sha256(self.audio),"words":[{"text":"hola","start":1.1,"end":2.1}]}
        result=evaluate(self.audio,a,b)
        self.assertEqual(result["wer"],.5)
        self.assertAlmostEqual(result["boundary_mae_seconds"],.1)
        self.assertEqual(result["unambiguous_matches"],1)
