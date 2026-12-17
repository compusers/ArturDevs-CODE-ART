import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from production_config import resolve
from media_qa import inspect_configured


class ConfiguredMediaTests(unittest.TestCase):
    def flags(self):
        return resolve({"topic":"Synthetic QA","preset":"identity","formats":["vertical"],
                        "music":False,"sound_effects":False,"max_duration_seconds":1})

    def test_wrong_format_set_rejected(self):
        r=self.flags()
        with self.assertRaises(ValueError):
            inspect_configured({"horizontal":"not-run.mp4"},r["values"],r["configuration_sha256"],6)

    def test_duration_limit_rejected(self):
        r=self.flags()
        with self.assertRaises(ValueError):
            inspect_configured({"vertical":"not-run.mp4"},r["values"],r["configuration_sha256"],31)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg/FFprobe required")
    def test_single_silent_full_hd_real_export(self):
        r=self.flags()
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"silent.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=teal:size=1080x1920:rate=30",
                            "-frames:v","6","-c:v","libx264","-pix_fmt","yuv420p","-an",str(p)],
                           check=True,capture_output=True,timeout=30)
            result=inspect_configured({"vertical":p},r["values"],r["configuration_sha256"],6)
            self.assertIsNone(result["vertical"]["audio"])
            self.assertEqual(result["vertical"]["size"],[1080,1920])
