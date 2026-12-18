"""Phonetic lexical, CTC, offline dependency and recovery tests.

Acoustic posterior fixtures are synthetic, not pretrained-model inference.
"""
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
import numpy as np
from studio.contract import sha256
from studio.karaoke import make_draft,finalize
from studio.phoneme_lexicon import pronunciation,encode_words,IDS,BLANK,IPA
from studio.phonetic_ctc import word_candidates,viterbi,validate_scores,MAX_CELLS
from studio.phonetic_model import readiness,verify_weights,MODEL_ID,MODEL_REVISION,WEIGHTS_SHA256
from studio.phonetic_pipeline import (chunks,decode_pcm,acoustic_scores,candidates_to_draft,preflight_local)

def posterior(labels):
    probs=np.full((len(labels),len(IPA)),.001,dtype=np.float32)
    probs[np.arange(len(labels)),labels]=1-.001*(len(IPA)-1)
    return np.log(probs)

def model_fixture(pcm):
    count=(len(pcm)-400)//320+1
    return posterior([BLANK]*count)

PROVENANCE={"model":MODEL_ID,"model_revision":MODEL_REVISION,"weights_sha256":WEIGHTS_SHA256}

class LexiconTests(unittest.TestCase):
    def test_mexican_g2p(self):
        self.assertEqual(pronunciation("¡México!"),["m","e","x","i","k","o"])
        self.assertEqual(pronunciation("guitarra"),["ɡ","i","t","a","r","a"])
        self.assertEqual(pronunciation("chile"),["t","ʃ","i","l","e"])
        self.assertEqual(pronunciation("pingüino"),["p","i","n","ɡ","w","i","n","o"])
        self.assertEqual(pronunciation("zapato"),["s","a","p","a","t","o"])
        self.assertEqual(pronunciation("llave"),["ʝ","a","b","e"])
    def test_allophones(self):
        p=encode_words(["vida"])[0]
        self.assertEqual(set(p[0]),{IDS["b"],IDS["β"]})
        self.assertIn(IDS["ð"],p[2])
    def test_override_and_invalid(self):
        with self.assertRaisesRegex(ValueError,"word 1"):encode_words(["25.4"])
        self.assertEqual(encode_words(["MP3"],{"mp3":["e","m","e","p","e","t","ɾ","e","s"]})[0][0],(IDS["e"],))
        with self.assertRaisesRegex(ValueError,"override token"):encode_words(["a"],{"a":["[PAD]"]})
        with self.assertRaises(ValueError):encode_words(["a"],{"a":"a"})

class CTCTests(unittest.TestCase):
    def test_absolute_gap_and_repeated_word(self):
        words=encode_words(["a","a"])
        labels=[BLANK]*10+[IDS["a"]]*4+[BLANK]*15+[IDS["a"]]*5+[BLANK]*16
        p=posterior(labels);r=word_candidates(p,words,duration=1)
        self.assertEqual([(w["start"],w["end"]) for w in r],[(.2,.28),(.58,.68)])
        self.assertTrue(all(w["source"]=="phonetic" for w in r))
    def test_repeated_phone_requires_blank(self):
        with self.assertRaisesRegex(ValueError,"no monotone"):viterbi(posterior([IDS["a"]]*2),encode_words(["a","a"]))
    def test_word_delimiter(self):
        t=[BLANK]*3+[IDS["a"]]*3+[IDS["|"]]*4+[IDS["e"]]*5+[BLANK]*5
        r=word_candidates(posterior(t),encode_words(["a","e"]),duration=.4)
        self.assertEqual([(x["start"],x["end"]) for x in r],[(.06,.12),(.2,.3)])
    def test_silence_rejected(self):
        r=word_candidates(posterior([BLANK]*50),encode_words(["hola","mundo"]),duration=1)
        self.assertTrue(all(w["start"] is None and w["end"] is None and w["source"]=="unmarked" for w in r))
    def test_low_confidence_offset_rejected(self):
        # Correct vowel observed, missing the last phoneme.
        r=word_candidates(posterior([BLANK]*5+[IDS["s"]]*3+[IDS["i"]]*3+[BLANK]*9),
                          encode_words(["sin"]),duration=.4)
        self.assertIsNone(r[0]["start"])
    def test_invalid_probabilities_and_budget(self):
        with self.assertRaises(ValueError):validate_scores(np.zeros((2,len(IPA)),dtype=np.float32))
        p=posterior([BLANK]*50);p[0,0]=np.nan
        with self.assertRaises(ValueError):validate_scores(p)
        with patch("studio.phonetic_ctc.MAX_CELLS",10):
            with self.assertRaisesRegex(ValueError,"budget"):viterbi(posterior([BLANK]*50),encode_words(["hola"]))
    def test_clock_mismatch(self):
        with self.assertRaisesRegex(ValueError,"clock"):word_candidates(posterior([BLANK]*50),encode_words(["hola"]),duration=3)

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.audio=self.root/"audio.wav";self.lyrics=self.root/"lyrics.txt"
        with wave.open(str(self.audio),"wb") as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(bytes(32000))
        self.lyrics.write_text("a a",encoding="utf-8")
    def tearDown(self):self.tmp.cleanup()
    def test_pcm_and_preflight(self):
        pcm=decode_pcm(self.audio)
        self.assertEqual(len(pcm),16000)
        out=preflight_local(self.audio,self.lyrics)
        self.assertEqual(out["words"],2);self.assertEqual(out["phones"],2)
        self.assertFalse(out["alignment_performed"]);self.assertEqual(out["audio_sha256"],sha256(self.audio))
    def test_global_chunk_grid(self):
        pieces=list(chunks(43*16000))
        self.assertEqual(len(pieces),3)
        self.assertEqual(pieces[0][:3],(0,1000,0))
        self.assertEqual(pieces[1][:3],(1000,2000,900))
        self.assertEqual(pieces[-1][1],(43*16000-400)//320+1)
        for a,b,offset,stop in pieces:
            self.assertGreaterEqual((stop-offset*320-400)//320+1,b-offset)
    def test_resume_after_failure_and_corruption(self):
        pcm=np.zeros(22*16000,dtype=np.float32);cache=self.root/"cache";key="a"*64
        calls=[]
        def interrupted(chunk):
            calls.append(len(chunk))
            if len(calls)==2:raise RuntimeError("simulated process failure")
            return model_fixture(chunk)
        with self.assertRaisesRegex(RuntimeError,"simulated"):acoustic_scores(pcm,cache,key,lambda:interrupted)
        r,stats=acoustic_scores(pcm,cache,key,lambda:model_fixture)
        self.assertEqual((stats["built"],stats["reused"]),(1,1))
        self.assertEqual(len(r),(len(pcm)-400)//320+1)
        f=cache/key/"phoneme-0000.npy";f.write_bytes(b"corrupt")
        r2,stats=acoustic_scores(pcm,cache,key,lambda:model_fixture)
        self.assertEqual((stats["built"],stats["reused"]),(1,1))
        self.assertTrue(np.array_equal(r,r2))
        r3,stats=acoustic_scores(pcm,cache,key,lambda:(_ for _ in ()).throw(AssertionError("model loaded on full reuse")))
        self.assertEqual(stats["reused"],2);self.assertTrue(np.array_equal(r,r3))
    def test_review_gate_and_provenance(self):
        draft=make_draft(self.audio,self.lyrics)
        p=posterior([BLANK]*10+[IDS["a"]]*4+[BLANK]*15+[IDS["a"]]*5+[BLANK]*16)
        d=candidates_to_draft(draft,p,encode_words(["a","a"]),PROVENANCE)
        self.assertEqual(d["phonetic_matches"],2);self.assertEqual(d["observed_matches"],0)
        with self.assertRaisesRegex(ValueError,"timing/review"):finalize(self.audio,self.lyrics,d)
        d["lines"][0]["reviewed"]=True
        self.assertEqual(finalize(self.audio,self.lyrics,d)["reviewed_phonetic_words"],2)
        d["phonetic_alignment"]["weights_sha256"]="bad"
        with self.assertRaisesRegex(ValueError,"timing/review"):finalize(self.audio,self.lyrics,d)
    def test_missing_or_untrusted_weights(self):
        self.assertFalse(readiness(self.root)["ready_to_attempt"])
        with self.assertRaisesRegex(ValueError,"local model"):verify_weights(self.root)
        (self.root/"model.safetensors").write_bytes(b"fake")
        with self.assertRaisesRegex(ValueError,"SHA-256"):verify_weights(self.root)

class RecoveryIntegrationTests(unittest.TestCase):
    def test_project_bundle_restores_phonetic_cache(self):
        from studio.bundle import pack,restore
        from studio.project import initialize
        from studio.media import ff
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);assets=base/"assets";assets.mkdir()
            ff("-f","lavfi","-i","color=c=black:s=160x90:r=30:d=1","-c:v","libx264",assets/"clip.mp4")
            spec={"schema":1,"profile":"music","clips":[{"file":"clip.mp4","in":0,"out":1}],
                  "formats":["horizontal"],"audio":{"mode":"silent"},"caption_mode":"off"}
            edl=base/"edl.json";edl.write_text(json.dumps(spec))
            project=base/"project";initialize(edl,assets,project)
            pcm=np.zeros(16000,dtype=np.float32);key="b"*64
            expected,_=acoustic_scores(pcm,project/"checkpoints",key,lambda:model_fixture)
            bundle=base/"backup.zip";pack(project,bundle,"full")
            restored=base/"restored";restore(bundle,restored)
            actual,stats=acoustic_scores(pcm,restored/"checkpoints",key,
                                         lambda:(_ for _ in ()).throw(AssertionError("model invoked")))
            self.assertEqual(stats["reused"],1);self.assertTrue(np.array_equal(actual,expected))
    def test_progress_forwarded_once(self):
        from studio.execution import _phonetic_progress
        event=lambda n: ("STUDIO_EVENT "+json.dumps({"event":"phonetic_progress","completed":n,"total":2,"reused":0})+"\n").encode()
        with patch("studio.execution.emit") as emit:
            seen=_phonetic_progress(event(1),0);seen=_phonetic_progress(event(1)+event(2),seen)
            self.assertEqual(seen,2);self.assertEqual(emit.call_count,2)
            self.assertEqual(_phonetic_progress(b'STUDIO_EVENT {"event":"phonetic_progress","completed":99}',seen),2)
