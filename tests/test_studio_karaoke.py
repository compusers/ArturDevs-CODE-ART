"""Word-level import, editor, review and actual progressive subtitle rasterization."""
import copy,json,subprocess,tempfile,unittest,wave
from pathlib import Path
import numpy as np
from studio.karaoke import import_words,make_draft,finalize,editor_html
from studio.contract import sha256,cues,resolve
from studio.captions import ass
from studio.lyrics import approved_cues

class KaraokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        cls.audio=cls.root/"master.wav";cls.lyrics=cls.root/"lyrics.txt"
        with wave.open(str(cls.audio),"wb") as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(bytes(16000*2*5))
        cls.lyrics.write_text("Hola mundo\nHola otra vez\n",encoding="utf-8")
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def transcript(self):
        words=[{"text":w,"start":s,"end":e} for w,s,e in [("Hola",.2,.8),("mundo",1.2,1.8),("Hola",2,2.4),("otra",2.5,2.9),("vez",3.0,3.5)]]
        return {"audio_sha256":sha256(self.audio),"words":words}
    def draft(self,reviewed=True):
        d=make_draft(self.audio,self.lyrics,self.transcript())
        for line in d["lines"]:line["reviewed"]=reviewed
        return d
    def test_provider_adapters_and_binding(self):
        raw={"words":[{"type":"word","text":"Hola","start":.2,"end":.8},{"type":"spacing","text":" "},{"type":"audio_event","text":"(risa)"},{"type":"word","text":"mundo","start":None,"end":None}]}
        with self.assertRaisesRegex(ValueError,"confirm"):import_words(self.audio,raw,"scribe")
        x=import_words(self.audio,raw,"scribe",True)
        self.assertEqual(x["omitted_untimed_tokens"],1);self.assertEqual(x["source_binding"],"operator_confirmed")
        self.assertEqual(x["words"],self.transcript()["words"][:1])
        y=import_words(self.audio,{"segments":[{"words":[{"word":"Hola","start":.2,"end":.8}]}]},"whisperx",True)
        self.assertEqual(x["words"],y["words"])
        with self.assertRaisesRegex(ValueError,"another audio"):import_words(self.audio,{**raw,"audio_sha256":"wrong"},"scribe",True)
    def test_unmarked_draft_keeps_every_word(self):
        d=make_draft(self.audio,self.lyrics)
        self.assertEqual(d["total_words"],5);self.assertEqual(d["observed_matches"],0)
        self.assertTrue(all(w["start"] is None and w["end"] is None for l in d["lines"] for w in l["words"]))
        with self.assertRaisesRegex(ValueError,"need timing"):finalize(self.audio,self.lyrics,d)
    def test_missing_word_does_not_interpolate(self):
        t=self.transcript();t["words"].pop(1)
        d=make_draft(self.audio,self.lyrics,t)
        self.assertEqual(d["observed_matches"],4);self.assertIsNone(d["lines"][0]["words"][1]["start"])
        d["lines"][1]["reviewed"]=True
        x=finalize(self.audio,self.lyrics,d,True);self.assertEqual(len(x["unresolved"]),1);self.assertEqual(x["matched_words"],3)
        path=self.root/"partial.json";path.write_text(json.dumps(x))
        with self.assertRaisesRegex(ValueError,"unresolved"):approved_cues(path,self.audio,5)
    def test_review_required_and_hash(self):
        d=self.draft(False)
        with self.assertRaisesRegex(ValueError,"need timing"):finalize(self.audio,self.lyrics,d)
        d["audio_sha256"]="bad"
        with self.assertRaisesRegex(ValueError,"different"):finalize(self.audio,self.lyrics,d)
    def test_exact_text_and_no_overlaps(self):
        d=self.draft();d["lines"][0]["words"][1]["text"]="changed"
        with self.assertRaisesRegex(ValueError,"canonical"):finalize(self.audio,self.lyrics,d)
        d=self.draft();d["lines"][0]["words"][1]["start"]=.7
        with self.assertRaisesRegex(ValueError,"need timing"):finalize(self.audio,self.lyrics,d)
        d=self.draft();d["lines"][1]["words"][0]["start"]=1.6
        with self.assertRaisesRegex(ValueError,"need timing"):finalize(self.audio,self.lyrics,d)
    def test_manual_finalize_and_progressive_ass(self):
        d=self.draft()
        d["lines"][0]["words"][0]["source"]="manual"
        a=finalize(self.audio,self.lyrics,d)
        self.assertEqual(a["matched_words"],5);self.assertEqual(a["unresolved"],[])
        self.assertEqual(a["cues"][0]["words"][0],{"time":.2,"end":.8,"text":"Hola"})
        script=ass(a["cues"]);self.assertIn(r"{\kf60}Hola{\k40}\h",script)
        self.assertIn(r"{\kf60}mundo",script)
        path=self.root/"complete.json";path.write_text(json.dumps(a))
        self.assertEqual(approved_cues(path,self.audio,5),a["cues"])
    def test_progressive_rendered_pixels(self):
        out=self.root/"progressive.ass";out.write_text(ass(finalize(self.audio,self.lyrics,self.draft())["cues"]))
        def pixels(t):
            raw=subprocess.check_output(["ffmpeg","-v","error","-f","lavfi","-i","color=c=black:s=640x360:r=30:d=2","-vf",f"ass={out}","-ss",str(t),"-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","-"])
            rgb=np.frombuffer(raw,dtype=np.uint8).reshape((360,640,3))
            return int(((rgb[:,:,0]>160)&(rgb[:,:,1]>140)&(rgb[:,:,2]<110)).sum())
        early,mid,full,gap,next_word=[pixels(t) for t in (.233,.5,.83,1.1,1.6)]
        self.assertLess(early,mid);self.assertLess(mid,full)
        self.assertAlmostEqual(full,gap,delta=10);self.assertGreater(next_word,gap)
    def test_editor_is_offline_and_canonical(self):
        d=self.draft();out=self.root/"editor.html";editor_html(self.audio,self.lyrics,d,out)
        html=out.read_text();self.assertIn("connect-src 'none'",html);self.assertIn(sha256(self.audio),html)
        self.assertNotIn("{{DRAFT_JSON}}",html);self.assertNotIn("{{EDITOR_JS}}",html)
        self.assertNotIn(str(self.audio),html)
        d["lines"][0]["words"][0]["text"]="<script>"
        with self.assertRaisesRegex(ValueError,"canonical"):editor_html(self.audio,self.lyrics,d,self.root/"invalid.html")
    def test_slash_phrase_marker(self):
        path=self.root/"slash.txt";path.write_text("Hola mundo / Hola otra vez")
        d=make_draft(self.audio,path,self.transcript());self.assertEqual(len(d["lines"]),2)
        self.assertEqual(d["total_words"],5);self.assertEqual(d["observed_matches"],5)
    def test_optional_ends_validation(self):
        d=self.draft();a=finalize(self.audio,self.lyrics,d)["cues"]
        a[0]["words"][0]["end"]=1.3
        with self.assertRaisesRegex(ValueError,"out of order"):cues(a,5)
