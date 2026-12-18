import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from studio.academy_lms import package,xapi,IMS,ADL
from studio.contract import resolve,sha256
from studio.media import ff
from studio.render import render

class LMSTest(unittest.TestCase):
    def test_xapi_snapshot_idempotent_and_private(self):
        snapshot={"schema":1,"lesson_id":"f"*64,"duration":4,"position":4,"completed":[0],"question_count":1,"finished":True,"snapshot_at":"2026-12-18T12:00:00Z"}
        a=xapi(snapshot,"learner-demo","https://example.org","https://example.org/lesson")
        self.assertEqual(a,xapi(snapshot,"learner-demo","https://example.org","https://example.org/lesson"))
        self.assertTrue(a["result"]["completion"]);self.assertNotIn("score",a["result"])
        self.assertEqual(a["actor"]["account"]["name"],"learner-demo")
        for bad in (dict(snapshot,completed=[]),dict(snapshot,snapshot_at="2026-12-18"),dict(snapshot,position=99)):
            with self.assertRaises(ValueError):xapi(bad,"learner-demo","https://example.org","https://example.org/lesson")
        with self.assertRaises(ValueError):xapi(snapshot,"learner-demo","https://example.org/?secret=1","https://example.org/lesson")
    def test_real_scorm_zip(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);ff("-f","lavfi","-i","color=s=160x90:r=30:d=1","-c:v","libx264","-pix_fmt","yuv420p",p/"clip.mp4")
            spec={"schema":1,"profile":"academy","quality":"preview","formats":["horizontal"],"clips":[{"file":"clip.mp4","in":0,"out":1}],"audio":{"mode":"silent"},"watermark":False,"covers":False,"academy":{"title":"A & B","caption_delivery":"player"},"captions":[{"start":.1,"end":.9,"text":"Concepto"}]}
            render(resolve(spec,p),p,p/"delivery")
            # Packaging regenerates scripts from verified source, not arbitrary extras.
            (p/"delivery/secret.txt").write_text("not included")
            (p/"delivery/lesson.js").write_text("untrusted modification")
            report=package(p/"delivery",p/"lesson.zip")
            self.assertFalse(report["lms_certified"])
            with zipfile.ZipFile(p/"lesson.zip") as z:
                self.assertIsNone(z.testzip())
                self.assertNotIn("secret.txt",z.namelist())
                self.assertNotIn("untrusted modification",z.read("lesson.js").decode())
                xml=ET.fromstring(z.read("imsmanifest.xml"))
                res=xml.find(f".//{{{IMS}}}resource")
                self.assertEqual(res.get(f"{{{ADL}}}scormtype"),"sco")
                self.assertEqual(res.get("href"),"lesson.html")
                self.assertEqual(xml.find(f".//{{{IMS}}}title").text,"A & B")
                self.assertTrue({"lesson-lms.js","horizontal.mp4","captions.vtt"}<=set(z.namelist()))
                self.assertIn(b'lesson-lms.js',z.read("lesson.html"))
            self.assertEqual(sha256(p/"lesson.zip"),report["sha256"])
            with (p/"delivery/horizontal.mp4").open("ab") as f:f.write(b"x")
            with self.assertRaises(ValueError):package(p/"delivery",p/"bad.zip")
