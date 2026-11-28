"""Deterministic resource-counter and availability tests without ROS."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ros_sim.benchmark import Benchmark, cgroup_stats


class BenchmarkTests(unittest.TestCase):
    def test_metrics_and_warmup(self):
        time = [0.]
        def stats():
            return {"cpu_usage_usec": int(2e6 * time[0]), "memory_bytes": int(100 + time[0])}
        b = Benchmark("basic", clock=lambda: time[0], stats=stats)
        for t in range(31):
            time[0] = float(t)
            b.observe({"odom": [0,0,0], "imu_z": None if t == 20 else 9.81, "clock_s": t/2})
        report = b.report()
        self.assertAlmostEqual(report["mean_cpu_cores"], 2)
        self.assertAlmostEqual(report["real_time_factor"], .5)
        self.assertEqual(report["sampled_peak_cgroup_memory_bytes"], 130)
        self.assertEqual(report["steady_state_samples"], 21)
        self.assertAlmostEqual(report["fresh_fraction"]["imu_z"], 20/21)
        self.assertTrue(report["all_signals_seen"])

    def test_missing_cgroup_and_missing_signal(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(cgroup_stats(Path(root)), {"cpu_usage_usec": None, "memory_bytes": None})
            b = Benchmark("arm", clock=lambda: 0., stats=lambda: cgroup_stats(Path(root)))
            report = b.report()
            self.assertIsNone(report["mean_cpu_cores"])
            self.assertIsNone(report["real_time_factor"])
            self.assertFalse(report["all_signals_seen"])
            self.assertIsNone(report["fresh_fraction"]["arm"])

    def test_clock_reversal(self):
        time = [0.]
        b = Benchmark("arm", clock=lambda: time[0], stats=lambda: {"cpu_usage_usec": None, "memory_bytes": None})
        b.observe({"clock_s": 3, "arm": [0,0,0,0]})
        time[0] = 2.
        b.observe({"clock_s": 1, "arm": [0,0,0,0]})
        self.assertEqual(b.report()["clock_reversals"], 1)
        self.assertIsNone(b.report()["real_time_factor"])
