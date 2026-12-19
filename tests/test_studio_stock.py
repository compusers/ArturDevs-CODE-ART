import json,tempfile,unittest
from pathlib import Path
from copy import deepcopy
from studio.contract import resolve,sha256
from studio.media import ff,preflight
from studio.stock_policy import grant,orientation
from studio.stock_catalog import register,credits_for

def metadata(provider="videezy",license="videezy-standard",kind="stock",credit="Free Stock Footage by Videezy.com"):
    return {"provider":provider,"license":license,"kind":kind,"asset_id":"synthetic-fixture","author":"Synthetic fixture","source_url":"https://www.videezy.com/","license_url":"https://support.videezy.com/","reviewed":True,"review_date":"2026-12-19","credit":credit,"tags":["cafe","urban"],"rights_confirmed":True,"cost":"free"}

class StockTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.assets=self.root/"assets";self.assets.mkdir()
        self.clip=self.root/"clip.mp4"
        ff("-f","lavfi","-i","color=c=blue:s=160x90:r=30:d=0.4","-c:v","libx264","-pix_fmt","yuv420p",self.clip)
        self.cat=self.assets/"catalog.json"
        self.entry=register(self.clip,self.assets,self.cat,metadata())
        self.spec={"schema":1,"profile":"commercial","quality":"preview","formats":["horizontal"],"clips":[{"file":self.entry["file"],"in":0,"out":.4}],"audio":{"mode":"silent"},"covers":False,"watermark":False,"media_policy":{"catalog":"catalog.json"}}
    def tearDown(self):self.temp.cleanup()
    def test_catalog_idempotent_and_hash(self):
        self.assertEqual(register(self.clip,self.assets,self.cat,metadata()),self.entry)
        p=resolve(self.spec,self.assets); self.assertEqual(preflight(p,self.assets)[self.entry["file"]]["native_orientation"],"horizontal")
        self.assertEqual(sha256(self.clip),self.entry["sha256"])
        with (self.assets/self.entry["file"]).open("ab") as f:f.write(b"tamper")
        with self.assertRaisesRegex(ValueError,"hash"):preflight(p,self.assets)
    def test_licence_rejection(self):
        for k,v in [("credit",""),("reviewed",False),("rights_confirmed",False),("cost","paid"),("license","unknown"),("credit","{\\pos(1,1)}"),("source_url","https://example.com/?secret=1")]:
            with self.subTest(k=k),self.assertRaises(ValueError):grant({**metadata(),k:v})
        doc=json.loads(self.cat.read_text());doc["entries"][0]["metadata"]=metadata("mixkit","mixkit-restricted",credit="")
        self.cat.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError,"commercial"):preflight(resolve(self.spec,self.assets),self.assets)
    def test_orientation_and_policy(self):
        self.assertEqual(orientation({"width":90,"height":160,"side_data_list":[{"side_data_type":"Display Matrix","rotation":90}]}),"horizontal")
        for fmt in ["vertical","square"]:
            with self.assertRaisesRegex(ValueError,"orientation"):preflight(resolve({**self.spec,"formats":[fmt]},self.assets),self.assets)
        with self.assertRaisesRegex(ValueError,"disabled"):preflight(resolve({**self.spec,"media_policy":{"catalog":"catalog.json","external":False}},self.assets),self.assets)
        with self.assertRaises(ValueError):resolve({**self.spec,"media_policy":{"catalog":"catalog.json","budget":"paid"}},self.assets)
    def test_unlisted_asset(self):
        self.cat.write_text('{"schema":1,"entries":[]}')
        with self.assertRaisesRegex(ValueError,"catalogue record"):preflight(resolve(self.spec,self.assets),self.assets)
    def test_render_credit_and_portable_catalogue(self):
        from studio.project import initialize,run_project
        from studio.bundle import pack,restore
        import numpy as np
        spec=self.root/"edl.json";spec.write_text(json.dumps(self.spec));pr=self.root/"project"
        initialize(spec,self.assets,pr);result=run_project(pr)
        result_path=Path(result["output"])
        self.assertTrue((result_path/"media-credits.json").exists())
        self.assertEqual(result["outputs"]["horizontal"]["frames"],12)
        # Validate bright attribution pixels on a solid blue fixture; no watermark or captions.
        frame=np.frombuffer(ff("-i",result_path/"horizontal.mp4","-frames:v",1,"-f","rawvideo","-pix_fmt","rgb24","-"),dtype=np.uint8).reshape(360,640,3)
        self.assertGreater(np.sum((frame[:150,:,0]>180)&(frame[:150,:,1]>180)),20)
        z=self.root/"archive.zip";pack(pr,z,"full");dest=self.root/"restored";restore(z,dest)
        self.assertEqual(sha256(dest/"assets/catalog.json"),sha256(self.cat))
        self.assertEqual(run_project(dest)["outputs"]["horizontal"]["sha256"],result["outputs"]["horizontal"]["sha256"])

if __name__=="__main__":unittest.main()
