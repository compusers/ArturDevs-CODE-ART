import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from studio.media import ff
from studio.stock_catalog import register
from studio.stock_edit import suggest,approve
from studio.contract import resolve
from test_studio_stock import metadata

class StockEditing(unittest.TestCase):
    def test_native_selection_and_review(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=p/"assets";a.mkdir();catalog=a/"cat.json"
            for name,sz,color in (("h","160x90","blue"),("v","90x160","red")):
                clip=p/(name+".mp4");ff("-f","lavfi","-i",f"color=c={color}:s={sz}:r=30:d=2","-c:v","libx264","-pix_fmt","yuv420p",clip);register(clip,a,catalog,{**metadata(),"asset_id":name})
            brief={"schema":1,"formats":["horizontal","vertical"],"duration":1,"scenes":[{"end":1,"query":"café"}]}
            draft=suggest(brief,a,"cat.json",detect_scenes=True)
            self.assertFalse(draft["plans"]["horizontal"]["unresolved"])
            self.assertFalse(draft["plans"]["vertical"]["unresolved"])
            self.assertNotEqual(draft["plans"]["horizontal"]["clips"][0]["file"],draft["plans"]["vertical"]["clips"][0]["file"])
            with self.assertRaisesRegex(ValueError,"review"):approve(draft,"horizontal",a,False)
            self.assertEqual(resolve(approve(draft,"vertical",a,True),a)["frames"],30)
            bad={**brief,"scenes":[{"end":1,"query":"mountain"}]}
            d=suggest(bad,a,"cat.json");self.assertTrue(d["plans"]["horizontal"]["unresolved"])
            with self.assertRaisesRegex(ValueError,"unresolved"):approve(d,"horizontal",a,True)
    def test_matching_frame_clock_with_measured_onsets(self):
        from studio.stock_edit import clock
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"audio.wav";ff("-f","lavfi","-i","sine=frequency=450:d=2",p)
            brief={"schema":1,"formats":["horizontal"],"duration":2,"snap_seconds":.2,"transition":.1,"scenes":[{"end":1,"query":"urban"},{"end":2,"query":"coffee"}]}
            with patch("studio.analysis.rhythm",return_value={"onset_candidates":[1.1,1.9]}):
                b,r,q,tr,obs=clock(brief,p)
            self.assertEqual(b,[0,33,60]);self.assertEqual(r,[0,30,60]);self.assertEqual(obs,[33,57]);self.assertEqual(tr,3)
if __name__=="__main__":unittest.main()
