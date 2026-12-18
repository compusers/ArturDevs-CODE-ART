"""Run the CLI in a separate OS process; SIGTERM process group then resume."""
import json,os,signal,subprocess,sys,tempfile,time
from pathlib import Path
from studio.media import ff
from studio.checkpoint import cache_root

def main():
    if os.name=="nt":raise SystemExit("POSIX process-group test only")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        ff("-f","lavfi","-i","testsrc2=s=320x180:r=30:d=6","-c:v","libx264","-pix_fmt","yuv420p",root/"clip.mp4")
        spec={"schema":1,"profile":"music","quality":"preview","formats":["horizontal","vertical"],
              "clips":[{"file":"clip.mp4","in":0,"out":6}],"audio":{"mode":"silent"},"watermark":False,
              "covers":False,"segment_seconds":1}
        manifest=root/"edl.json";manifest.write_text(json.dumps(spec));out=root/"done"
        args=[sys.executable,"-m","studio","render",str(manifest),"--assets",str(root),"--output",str(out)]
        with (root/"first.log").open("w") as err:
            process=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=err,start_new_session=True)
            journals=[];state=None;deadline=time.monotonic()+60
            try:
                while time.monotonic()<deadline:
                    journals=list(cache_root(out).glob("*/state.json"))
                    if journals:
                        state=json.loads(journals[0].read_text())
                        if "horizontal-segment-0000.mp4" in state["artifacts"]:break
                    if process.poll() is not None:raise RuntimeError("render completed or failed before interruption")
                    time.sleep(.04)
                else:raise TimeoutError("no checkpoint found")
            finally:
                if process.poll() is None:os.killpg(process.pid,signal.SIGTERM)
                process.wait(timeout=15)
        assert process.returncode!=0 and not out.exists()
        p=subprocess.run(args,check=True,capture_output=True,text=True)
        report=json.loads((out/"render-report.json").read_text())
        assert report["checkpoint"]["reused"]>=len(state["artifacts"])
        assert all(x["decoded"] for x in report["outputs"].values())
        print(json.dumps({"terminated_process":True,"before":len(state["artifacts"]),"reused":report["checkpoint"]["reused"],"final_formats":list(report["outputs"]),"decoded":True}))
if __name__=="__main__":main()
