import json,shutil,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from studio.bundle import pack,restore
from studio.contract import sha256
from studio.media import ff
from studio.project import initialize,project_status,run_project,export_verified
from studio.monitor import write_snapshot

class ProjectTests(unittest.TestCase):
    def test_portable_partial_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);assets=base/"assets";assets.mkdir()
            ff("-f","lavfi","-i","testsrc2=s=160x90:r=30:d=2","-c:v","libx264",assets/"clip.mp4")
            spec={"schema":1,"profile":"music","formats":["horizontal","vertical"],"quality":"preview",
                  "clips":[{"file":"clip.mp4","in":0,"out":2}],"audio":{"mode":"silent"},"segment_seconds":1,
                  "watermark":False,"covers":False}
            manifest=base/"edl.json";manifest.write_text(json.dumps(spec))
            (assets/"lyrics.txt").write_text("Test lyric")
            project=base/"project";initialize(manifest,assets,project,["lyrics.txt"])
            from studio.segments import render_piece
            def interrupt(piece,paths,dest,work,size,*args,**kwargs):
                if size[1]>size[0]:raise KeyboardInterrupt("fixture")
                return render_piece(piece,paths,dest,work,size,*args,**kwargs)
            with patch("studio.segments.render_piece",side_effect=interrupt):
                with self.assertRaises(KeyboardInterrupt):run_project(project)
            state=project_status(project,True);self.assertEqual(state["state"],"interrupted")
            self.assertGreater(state["checkpoint"]["valid"],0)
            write_snapshot(state,base/"status.html");self.assertIn("interrupted",(base/"status.html").read_text())
            partial=export_verified(project,base/"partial")
            self.assertEqual(partial["formats"],["horizontal"])
            lean=base/"checkpoint.zip";pack(project,lean,"checkpoints")
            full=base/"full.zip";pack(project,full,"full")
            with self.assertRaises(ValueError):restore(lean,base/"no-assets")
            restore(full,base/"restored-full")
            self.assertEqual(sha256(base/"restored-full/assets/clip.mp4"),sha256(assets/"clip.mp4"))
            self.assertEqual((base/"restored-full/assets/lyrics.txt").read_text(),"Test lyric")
            # Remove original project: continue only from transferred bytes and original input.
            shutil.rmtree(project)
            restored=base/"new-project";restore(lean,restored,assets)
            result=run_project(restored)
            self.assertEqual(result["state"],"complete")
            output=Path(result["output"]);info=json.loads((output/"render-report.json").read_text())
            self.assertGreaterEqual(info["checkpoint"]["reused"],state["checkpoint"]["valid"])
            self.assertEqual(sha256(output/"horizontal.mp4"),sha256(base/"partial/horizontal.mp4"))
            self.assertEqual(run_project(restored)["signature"],result["signature"])
            self.assertEqual(project_status(restored,True)["state"],"complete")
            # Restoring mismatched original media is rejected.
            (assets/"clip.mp4").write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError,"asset mismatch"):restore(lean,base/"bad",assets)
    def test_zip_paths_and_compression_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);bad=p/"bad.zip"
            with zipfile.ZipFile(bad,"w") as z:
                z.writestr("../escaped.txt","bad")
                z.writestr("bundle-index.json","{}")
            with self.assertRaises(ValueError):restore(bad,p/"restored")
            self.assertFalse((p/"escaped.txt").exists())
            self.assertFalse((p/"restored").exists())
