import tempfile
import unittest
from pathlib import Path
import numpy as np
from studio.contract import resolve
from studio.media import ff
from studio.render import render
from studio.normalization import eligible

class MaskTest(unittest.TestCase):
    def test_real_moving_blur(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)
            ff("-f","lavfi","-i","color=c=black:s=320x180:r=30:d=2","-vf","drawgrid=w=8:h=8:t=3:c=white","-c:v","libx264","-pix_fmt","yuv420p",p/"grid.mp4")
            mask={"from":[.05,.30,.28,.35],"to":[.67,.30],"ease":"linear"}
            spec={"schema":1,"profile":"academy","quality":"preview","formats":["horizontal"],"clips":[{"file":"grid.mp4","in":0,"out":2,"blur":{"horizontal":mask}}],"audio":{"mode":"silent"},"watermark":False,"covers":False,"segment_seconds":1}
            plan=resolve(spec,p)
            self.assertFalse(eligible(plan["clips"][0],{"fps":"30/1","nominal_fps":"30/1"}))
            render(plan,p,p/"out")
            def frame(t):
                raw=ff("-ss",t,"-i",p/"out/horizontal.mp4","-frames:v",1,"-pix_fmt","gray","-f","rawvideo","-")
                return np.frombuffer(raw,dtype=np.uint8).reshape(360,640)
            first,last=frame(.05),frame(1.9)
            # Left region blurred early; right region blurred late.
            self.assertLess(first[125:210,60:140].std(),last[125:210,60:140].std()*.65)
            self.assertLess(last[125:210,475:545].std(),first[125:210,475:545].std()*.65)
            mask["to"]=[.9,.9]
            with self.assertRaises(ValueError):resolve(spec,p)
