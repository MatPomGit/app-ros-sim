"""Offline contract and supervisor tests."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ros_sim.runtime import Simulator, WORLD, BRIDGE_ARGS, describe


class SimulationTests(unittest.TestCase):
    def test_world_and_contract(self):
        root = ElementTree.parse(WORLD).getroot()
        self.assertEqual(root.tag, "sdf")
        self.assertEqual(root.find(".//sensor/topic").text, "/monitor_sim/imu")
        self.assertEqual(describe()["bridge_direction"], "GZ_TO_ROS")
        self.assertTrue(all("[" in arg and "]" not in arg for arg in BRIDGE_ARGS))
        self.assertTrue(all("cmd_vel" not in arg for arg in BRIDGE_ARGS))

    def test_isolation_and_validation(self):
        for domain in (0, True, 233):
            with self.assertRaises(ValueError):
                Simulator(domain)
        with self.assertRaises(ValueError):
            Simulator(partition="bad;partition")
        sim = Simulator()
        sim.env.pop("ROS_SIM_ISOLATED", None)
        with self.assertRaisesRegex(RuntimeError, "isolated"):
            sim.move()

    def test_shutdown_and_bridge_restart(self):
        sim = Simulator()
        sim.sim = Mock()
        sim.sim.poll.return_value = None
        with patch.object(sim, "_spawn") as spawn, patch.object(sim, "_stop") as stop:
            sim.start_bridge()
            sim.stop_bridge()
            sim.start_bridge()
            sim.close()
            self.assertEqual(spawn.call_count, 2)
            self.assertEqual(stop.call_count, 3)
            self.assertIsNone(sim.sim)
            self.assertIsNone(sim.bridge)


if __name__ == "__main__":
    unittest.main()
