"""Preview protocol, stale data and thumbnail tests without ROS."""
import base64
from pathlib import Path
import struct
import sys
import time
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ros_sim.preview import Latest, encode, decode, image_thumbnail, FIELDS
from sim_panel import Job


class PreviewTests(unittest.TestCase):
    def test_expiry(self):
        now = [0.0]
        latest = Latest(lambda: now[0])
        latest.put("clock_s", 1.0)
        self.assertEqual(decode(encode(latest.snapshot()))["clock_s"], 1.0)
        now[0] = 3.1
        self.assertIsNone(latest.snapshot()["clock_s"])

    def test_color_and_depth(self):
        image = SimpleNamespace(encoding="bgr8", width=1, height=1, step=4,
                                data=bytes([1, 2, 3, 0]))
        self.assertEqual(base64.b64decode(image_thumbnail(image)), bytes([3, 2, 1])*4800)
        depth = SimpleNamespace(encoding="32FC1", width=1, height=1, step=4,
                                is_bigendian=True, data=struct.pack(">f", 5))
        self.assertEqual(base64.b64decode(image_thumbnail(depth, True)), bytes([128])*4800)
        depth.data = struct.pack(">f", float("inf"))
        self.assertEqual(base64.b64decode(image_thumbnail(depth, True)), bytes(4800))
        image.step = 2
        self.assertIsNone(image_thumbnail(image))

    def test_protocol_rejects_bad_frames(self):
        frame = dict.fromkeys(FIELDS)
        frame["rgb"] = "bad"
        with self.assertRaises(ValueError):
            decode(encode(frame))
        frame["rgb"] = None
        frame["scan"] = {"start": 0, "step": 1, "ranges": [1]*182}
        with self.assertRaises(ValueError):
            decode(encode(frame))

    def test_child_frames_separate_from_logs(self):
        job = Job()
        frame = dict.fromkeys(FIELDS)
        frame["clock_s"] = 2.0
        line = encode(frame)
        job.start("start", [sys.executable, "-u", "-c",
                             "import sys,time; print('technical log',file=sys.stderr); print(" +
                             repr(line) + "); time.sleep(2)"])
        try:
            deadline = time.monotonic() + 1.5
            while job.snapshot()["preview"] is None and time.monotonic() < deadline:
                time.sleep(0.02)
            state = job.snapshot()
            self.assertEqual(state["preview"]["clock_s"], 2.0)
            self.assertNotIn(line, state["log"])
        finally:
            job.reader.join(5)
        self.assertFalse(job.reader.is_alive())
        self.assertIsNone(job.snapshot()["preview"])
        self.assertIn("technical log", job.snapshot()["log"])
