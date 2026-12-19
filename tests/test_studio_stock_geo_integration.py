import json,tempfile,unittest,wave
from pathlib import Path
from unittest.mock import patch
import numpy as np
from studio.contract import resolve,sha256
from studio.media import ff,preflight,probe,stream
from studio.stock_catalog import register,credits_for
from studio.stock_policy import grant,orientation
from studio.geo_render import generate,make_segment
from studio.execution import RenderPaused
from studio.stock_edit import clock
from test_studio_geo import fixture
from test_studio_stock import metadata

class Integration(unittest.TestCase):
    def test_rotated_real_file_and_google_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);ff("-f","lavfi","-i","color=c=green:s=90x160:r=30:d=0.5","-c:v","libx264",p/"portrait.mp4")
            ff("-display_rotation","90","-i",p/"portrait.mp4","-c","copy",p/"rotated.mp4")
            self.assertEqual(orientation(stream(probe(p/"rotated.mp4"),"video")),"horizontal")
            a=p/"assets";a.mkdir();lic=metadata("google-earth","google-earth-film","geo","Google Earth | Imagery provider")
            lic.update(source_url="https://earth.google.com/",license_url="https://www.google.com/permissions/geoguidelines/")
            row=register(p/"rotated.mp4",a,a/"cat.json",lic)
            spec={"schema":1,"profile":"commercial","clips":[{"file":row["file"],"in":0,"out":.5}],"formats":["horizontal"],"audio":{"mode":"silent"},"media_policy":{"catalog":"cat.json"}}
            with self.assertRaisesRegex(ValueError,"commercial"):preflight(resolve(spec,a),a)
    def test_untracked_cache_does_not_bypass_decode(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/"assets";(a/"stock").mkdir(parents=True)
            f=p/"fake.mp4";f.write_bytes(b"not video")
            (a/"stock"/(sha256(f)+".mp4")).write_bytes(f.read_bytes())
            with self.assertRaises((ValueError,RuntimeError)):
                register(f,a,a/"cat.json",metadata("local","owned","original",""))
            self.assertFalse((a/"cat.json").exists())
    def test_credits_during_transition(self):
        plan={"media_policy":{},"clips":[{"file":"a"},{"file":"b"}]}
        inv={x:{"media_metadata":{"credit":x}} for x in ("a","b")}
        self.assertEqual(credits_for(plan,{"kind":"transition","clip":1},inv),["a","b"])
        self.assertEqual(credits_for(plan,{"kind":"body","clip":1},inv),["b"])
    def test_geo_interrupt_and_component_provenance(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s=fixture(p);s.update(duration=2.2,formats=["horizontal"]);s["camera"][1]["time"]=2.2
            # Induce a controlled interruption after a genuinely verified first segment.
            def pause(plan,size,start,*args):
                if start>=60:raise RenderPaused("fixture")
                return make_segment(plan,size,start,*args)
            with patch("studio.geo_render.make_segment",side_effect=pause):
                with self.assertRaises(RenderPaused):generate(s,p,p/"out",p/"cache")
            self.assertFalse((p/"out").exists())
            result=generate(s,p,p/"out",p/"cache");self.assertGreaterEqual(result["reused"],1);self.assertEqual(result["frames"],66)
            m=json.loads((p/"out/horizontal-metadata.json").read_text());self.assertEqual(m["components"][0]["sha256"],s["dataset_sha256"]);grant(m)
            # A commercial grant cannot hide a restricted dependency.
            component=metadata("mixkit","mixkit-restricted",credit="")
            m["components"].append({"sha256":"a"*64,"metadata":component})
            self.assertFalse(grant(m)[0])
    def test_actual_acoustic_cut(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"pulse.wav";rate=16000;x=np.zeros(rate*2,dtype="<i2")
            for sec in (.5,1.1,1.65):
                i=round(sec*rate);x[i:i+1600]=np.asarray(22000*np.sin(2*np.pi*440*np.arange(1600)/rate),dtype="<i2")
            with wave.open(str(p),"wb") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(x.tobytes())
            br={"schema":1,"formats":["horizontal"],"duration":2,"snap_seconds":.25,"scenes":[{"end":1,"query":"city"},{"end":2,"query":"coffee"}]}
            boundaries,requested,_,_,obs=clock(br,p)
            self.assertTrue(obs);self.assertIn(boundaries[1],obs);self.assertNotEqual(boundaries[1],requested[1]);self.assertEqual(boundaries[-1],60)
if __name__=="__main__":unittest.main()
