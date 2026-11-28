"""Container launcher unit tests; do not invoke a host container engine."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sim_container import choose_engine, run_isolated, build


class LauncherTests(unittest.TestCase):
    def test_explicit_engine_missing(self):
        with patch("sim_container.shutil.which", return_value=None):
            with self.assertRaises(RuntimeError):
                choose_engine("docker")

    def test_private_network_and_cleanup(self):
        with patch("sim_container.subprocess.run", return_value=Mock(returncode=0)) as invoke:
            self.assertEqual(run_isolated("docker", 20, 87, True), 0)
        commands = [c.args[0] for c in invoke.call_args_list]
        self.assertEqual(commands[0][:4], ["docker", "network", "create", "--internal"])
        self.assertIn("--rm", commands[1])
        self.assertIn("--cap-drop", commands[1])
        self.assertIn("--motion", commands[1])
        self.assertNotIn("--privileged", commands[1])
        self.assertNotIn("host", commands[1])
        self.assertEqual(commands[-1], ["docker", "network", "rm", commands[0][-1]])

    def test_scenario_passthrough(self):
        with patch("sim_container.subprocess.run", return_value=Mock(returncode=0)) as invoke:
            run_isolated("docker", 35, 87, scenario="outage", outage_seconds=7)
        command = invoke.call_args_list[1].args[0]
        self.assertEqual(command[-4:], ["--scenario", "outage", "--outage-seconds", "7"])

    def test_cleanup_after_interrupt(self):
        with patch("sim_container.subprocess.run", side_effect=[
                Mock(returncode=0), KeyboardInterrupt(), Mock(returncode=0), Mock(returncode=0)]) as invoke:
            with self.assertRaises(KeyboardInterrupt):
                run_isolated("docker")
        self.assertEqual(invoke.call_args_list[-1].args[0][1:3], ["network", "rm"])

    def test_build_uses_local_repository(self):
        with patch("sim_container.subprocess.run") as invoke:
            build("podman")
        self.assertEqual(invoke.call_args.args[0][:4], ["podman", "build", "--tag", "ros-sim:local"])
