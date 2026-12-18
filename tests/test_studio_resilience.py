import tempfile
import unittest
from pathlib import Path
from studio.execution import command, CommandTimeout, policy, RenderPaused
from studio.checkpoint import Checkpoints, status
from studio.normalization import eligible
import sys, time

class ResilienceTests(unittest.TestCase):
    def test_timeout(self):
        with policy(timeout=1,heartbeat=1):
            with self.assertRaises(CommandTimeout):
                command([sys.executable,"-c","import time; time.sleep(30)"])
    def test_pause_resume_and_failure(self):
        with tempfile.TemporaryDirectory() as root:
            key="a"*64
            ck=Checkpoints(root,key)
            ck.get("a.bin",lambda p:p.write_bytes(b"a"),lambda p:{"ok":True})
            ck.deadline=time.monotonic()-1
            ck.get("a.bin",lambda p:self.fail("rebuilt"),lambda p:{})
            with self.assertRaises(RenderPaused):
                ck.get("b.bin",lambda p:p.write_bytes(b"b"),lambda p:{})
            self.assertEqual(status(root,key)["state"],"paused")
            ck=Checkpoints(root,key)
            def fail(p):raise RuntimeError("fixture")
            with self.assertRaises(RuntimeError):ck.get("b.bin",fail,lambda p:{})
            self.assertEqual(status(root,key)["state"],"failed")
            ck=Checkpoints(root,key)
            ck.get("b.bin",lambda p:p.write_bytes(b"b"),lambda p:{})
            self.assertEqual(status(root,key)["valid"],2)
    def test_retry_only_timeout(self):
        with tempfile.TemporaryDirectory() as root:
            ck=Checkpoints(root,"b"*64,attempts=2); calls=[]
            def build(p):
                calls.append(1)
                if len(calls)==1:raise CommandTimeout("fixture")
                p.write_bytes(b"ok")
            ck.get("a.bin",build,lambda p:{})
            self.assertEqual(len(calls),2)
    def test_stateful_normalization_not_split(self):
        c=dict(speed=1,stabilize=False,fade=0,overlays=[],**{"in":0})
        src=dict(fps="30/1",nominal_fps="30/1")
        self.assertTrue(eligible(c,src))
        self.assertFalse(eligible(dict(c,stabilize=True),src))
        self.assertFalse(eligible(dict(c,speed=0.9),src))
