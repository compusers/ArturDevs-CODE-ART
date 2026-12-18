import json
import tempfile
import unittest
from pathlib import Path
from studio.academy import validate,export
from studio.academy_content import template

class LearningTest(unittest.TestCase):
    def test_templates(self):
        for kind in ("tutorial","microlearning","explanation"):
            data=template(kind,"Lección",20)
            resolved=validate(data,20)
            self.assertEqual(len(resolved["chapters"]),3)
            self.assertEqual(resolved["questions"],[])
    def test_hotspots_validated(self):
        item={"id":"point","start":1,"end":2,"title":"Concepto","description":"Explicación","x":.5,"y":.5,"jump":3}
        out=validate({"title":"Lección","hotspots":[item]},4)
        self.assertEqual(out["hotspots"][0]["jump"],3)
        for bad in (dict(item,x=1.5),dict(item,start=4),dict(item,jump=4)):
            with self.assertRaises(ValueError):validate({"title":"Lección","hotspots":[bad]},4)
        with self.assertRaises(ValueError):validate({"title":"Lección","hotspots":[item,item]},4)
    def test_question_branch(self):
        q={"time":1,"prompt":"Pregunta","options":["a","b"],"correct":0,"feedback":"Sí","remediation":.2,"next":2}
        self.assertEqual(validate({"title":"T","questions":[q]},4)["questions"][0]["next"],2)
        for bad in (dict(q,remediation=1),dict(q,next=.5)):
            with self.assertRaises(ValueError):validate({"title":"T","questions":[bad]},4)
    def test_version_bound_progress_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);video=p/"horizontal.mp4";video.write_bytes(b"fixture")
            data=validate({"title":"Lección","objectives":["Objetivo"]},4)
            export(data,p,"horizontal",[],4)
            read=lambda:json.loads((p/"lesson-data.js").read_text().split(" = ",1)[1].rstrip(";\n"))
            a=read();export(data,p,"horizontal",[],4);self.assertEqual(a["lesson_id"],read()["lesson_id"])
            video.write_bytes(b"changed");export(data,p,"horizontal",[],4);self.assertNotEqual(a["lesson_id"],read()["lesson_id"])
            self.assertTrue((p/"lesson-context.js").is_file())
