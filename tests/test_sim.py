"""Offline contract and supervisor tests."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ros_sim.runtime import Simulator, WORLD, BRIDGE_ARGS, describe, run_scenario, validate_scenario


from ros_sim.profiles import build_world, SCAN, RGBD


class SimulationTests(unittest.TestCase):
    def test_navigation_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(build_world('basic', tmp), WORLD)
            root = ElementTree.parse(build_world('navigation', tmp)).getroot()
            self.assertIsNotNone(root.find('.//sensor[@type="gpu_lidar"]'))
            self.assertIsNotNone(root.find('.//model[@name="front_wall"]'))
            self.assertIn(SCAN, describe('navigation')['topics'])
            self.assertNotIn(SCAN, describe()['topics'])
            with self.assertRaises(ValueError):
                build_world('../unknown', tmp)

    def test_arm_profile(self):
        from ros_sim.arm import JOINT_TOPIC, forward_kinematics
        with tempfile.TemporaryDirectory() as tmp:
            root = ElementTree.parse(build_world("arm", tmp)).getroot()
            self.assertIsNone(root.find('.//model[@name="monitor_robot"]'))
            self.assertEqual(len(root.findall('.//joint[@type="revolute"]')), 2)
            self.assertIn(JOINT_TOPIC, describe("arm")["topics"])
            self.assertNotIn("/monitor_sim/odom", describe("arm")["topics"])
            self.assertAlmostEqual(forward_kinematics(0, 0)[0], 0.65)
            with self.assertRaises(ValueError):
                validate_scenario("straight", 60, profile="arm")
            with self.assertRaises(ValueError):
                validate_scenario("sweep", 60)
            validate_scenario("sweep", 60, profile="arm")

    def test_environment_independent_of_sensors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = ElementTree.parse(build_world("basic", tmp, "corridor")).getroot()
            self.assertIsNotNone(root.find('.//model[@name="left_wall"]'))
            self.assertIsNone(root.find('.//sensor[@type="gpu_lidar"]'))
            root = ElementTree.parse(build_world("navigation", tmp, "open")).getroot()
            self.assertIsNotNone(root.find('.//sensor[@type="gpu_lidar"]'))
            self.assertIsNone(root.find('.//model[@name="front_wall"]'))
            self.assertEqual(describe("navigation")["environment"], "room")
            self.assertEqual(describe("basic", "corridor")["environment"], "corridor")

    def test_perception_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = ElementTree.parse(build_world("perception", tmp)).getroot()
            self.assertIsNotNone(root.find('.//sensor[@type="gpu_lidar"]'))
            camera = root.find('.//sensor[@type="rgbd_camera"]')
            self.assertIsNotNone(camera)
            self.assertEqual(camera.find("camera/image/width").text, "320")
            self.assertIn(RGBD + "/depth_image", describe("perception")["topics"])
            self.assertNotIn(RGBD + "/image", describe("navigation")["topics"])

    def test_world_and_contract(self):
        root = ElementTree.parse(WORLD).getroot()
        self.assertEqual(root.tag, "sdf")
        self.assertEqual(root.find(".//sensor/topic").text, "/monitor_sim/imu")
        self.assertEqual(describe()["bridge_direction"], "GZ_TO_ROS")
        self.assertTrue(all("[" in arg and "]" not in arg for arg in BRIDGE_ARGS))
        self.assertTrue(all("cmd_vel" not in arg for arg in BRIDGE_ARGS))

    def test_scenario_clock_and_fault(self):
        sim = Mock()
        sim.env = {"ROS_SIM_ISOLATED": "1"}
        now = [0.0]
        def delay(seconds):
            now[0] += seconds
        report = run_scenario(sim, "outage", 30, 5,
                              clock=lambda: now[0], delay=delay)
        sim.stop_bridge.assert_called_once()
        sim.start_bridge.assert_called_once()
        self.assertEqual([x["event"] for x in report["events"]],
                         ["bridge_stopped", "bridge_restarted"])
        self.assertGreaterEqual(report["events"][1]["elapsed_wall_s"] -
                                report["events"][0]["elapsed_wall_s"], 5)
        self.assertIn("/clock", describe()["topics"])
        with self.assertRaises(ValueError):
            validate_scenario("outage", 10, 5)

    def test_arc_and_isolation(self):
        sim = Mock()
        sim.env = {"ROS_SIM_ISOLATED": "1"}
        now = [0.0]
        def delay(seconds):
            now[0] += seconds
        run_scenario(sim, "arc", 6, clock=lambda: now[0], delay=delay)
        sim.move.assert_called_with(0.2, 0.35)
        sim.env = {}
        with self.assertRaises(RuntimeError):
            run_scenario(sim, "arc", 6)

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
