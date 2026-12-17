import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from audio_handoff import validate


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg/FFprobe required")
class AudioHandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.path=self.root/"voice.wav"
        # Synthetic PCM fixture, not speech.
        with wave.open(str(self.path),"wb") as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000)
            w.writeframes(b"\x01\x00"*16000)
        self.track={"id":"voice","filename":"voice.wav","expected_duration_seconds":1}

    def tearDown(self):
        self.tmp.cleanup()

    def check(self,**patch):
        return validate({"schema":1,"tracks":[{**self.track,**patch}]},self.root)

    def test_wav_bytes_and_hash(self):
        r=self.check(sha256=hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(r["status"],"ready")
        self.assertEqual(r["tracks"][0]["decoded_duration"],1)

    def test_real_mp3_decode(self):
        mp3=self.root/"voice.mp3"
        subprocess.run(["ffmpeg","-v","error","-i",str(self.path),str(mp3)],check=True,capture_output=True)
        self.assertEqual(self.check(filename="voice.mp3")["status"],"ready")

    def test_missing_file(self):
        self.assertEqual(self.check(filename="missing.mp3")["status"],"awaiting_audio")

    def test_path_traversal(self):
        self.assertEqual(self.check(filename="../voice.wav")["status"],"awaiting_audio")

    def test_corrupted_audio(self):
        self.path.write_bytes(b"bad wav");self.assertEqual(self.check()["status"],"awaiting_audio")

    def test_duration_discrepancy(self):
        self.assertEqual(self.check(expected_duration_seconds=2)["status"],"awaiting_audio")

    def test_mismatched_hash(self):
        self.assertEqual(self.check(sha256="0"*64)["status"],"awaiting_audio")
