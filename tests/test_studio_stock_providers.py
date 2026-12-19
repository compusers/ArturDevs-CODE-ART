import json,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from studio.stock_providers import search,download,normalize
from studio.media import ff
from studio.contract import sha256
from test_studio_stock import metadata

PX={"hits":[{"id":1,"pageURL":"https://pixabay.com/videos/one-1/","duration":2,"user":"Fixture","tags":"coffee, street","videos":{"medium":{"url":"https://cdn.pixabay.com/video/clip.mp4","width":640,"height":360},"bad":{"url":"http://localhost/x.mp4","width":640,"height":360}}}]}
PE={"videos":[{"id":2,"url":"https://www.pexels.com/video/2/","duration":2,"user":{"name":"Fixture"},"video_files":[{"link":"https://videos.pexels.com/video-files/x.mp4","width":360,"height":640}]}]}
class Providers(unittest.TestCase):
    def test_normalize_and_untrusted_urls(self):
        self.assertEqual(len(normalize("pixabay",PX)[0]["variants"]),1)
        self.assertEqual(normalize("pexels",PE)[0]["variants"][0]["orientation"],"vertical")
        for url in ["https://cdn.pixabay.com.evil.com/a.mp4","https://cdn.pixabay.com@localhost/a.mp4","https://cdn.pixabay.com/a.mp4?token=x"]:
            from studio.stock_providers import variant
            self.assertIsNone(variant(url,640,360,"pixabay"))
    def test_opt_in_cache_without_secret(self):
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{"PIXABAY_API_KEY":"fixture-key"}):
            calls=[]
            def fake(url,headers,limit):
                calls.append(url);return json.dumps(PX).encode()
            with self.assertRaisesRegex(ValueError,"offline"):search("pixabay","coffee",t,transport=fake)
            a=search("pixabay","coffee",t,True,fake);b=search("pixabay","coffee",t,False,fake)
            self.assertFalse(a["cached"]);self.assertTrue(b["cached"]);self.assertEqual(len(calls),1)
            self.assertNotIn("fixture-key","".join(p.read_text() for p in Path(t).glob("*.json")))
    def test_selected_download_simulated_transport_real_media(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);clip=p/"source.mp4";ff("-f","lavfi","-i","color=c=navy:s=160x90:r=30:d=0.4","-c:v","libx264","-pix_fmt","yuv420p",clip)
            doc={"schema":1,"provider":"pixabay","created":time.time(),"candidates":normalize("pixabay",PX)}
            c=doc["candidates"][0];m={**metadata("pixabay","pixabay-content",credit=""),**{k:c[k] for k in ("asset_id","author","source_url","license_url")}}
            def fake(url,headers,limit,f):f.write(clip.read_bytes())
            with self.assertRaises(ValueError):download(doc,"1","horizontal",m,p/"assets",p/"assets/catalog.json",transport=fake)
            with self.assertRaisesRegex(ValueError,"native"):download(doc,"1","vertical",m,p/"assets",p/"assets/catalog.json",True,fake)
            r=download(doc,"1","horizontal",m,p/"assets",p/"assets/catalog.json",True,fake)
            self.assertEqual(r["sha256"],sha256(clip))
            with self.assertRaisesRegex(ValueError,"provenance"):download(doc,"1","horizontal",{**m,"author":"Other"},p/"assets",p/"assets/catalog.json",True,fake)
if __name__=="__main__":unittest.main()
