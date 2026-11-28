"""Container launcher unit tests; do not invoke a host container engine."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, Mock
from contextlib import redirect_stdout
from io import StringIO

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sim_container import choose_engine, run_isolated, build, choose_preset, main, doctor


class LauncherTests(unittest.TestCase):
    def test_menu_defaults(self):
        with redirect_stdout(StringIO()):
            result = choose_preset(Mock(side_effect=["", "", ""]))
        self.assertEqual(result, (120, 87, "stationary", 5))

    def test_menu_outage_and_invalid_duration(self):
        with redirect_stdout(StringIO()):
            result = choose_preset(Mock(side_effect=["9", "4", "10", "20", "45", "t"]))
        self.assertEqual(result, (45, 87, "outage", 10))

    def test_cancel_menu_has_no_side_effects(self):
        with patch("sim_container.choose_preset", return_value=None), \
             patch("sim_container.choose_engine") as engine, \
             patch("sim_container.build") as build_image:
            self.assertEqual(main(["menu"]), 0)
        engine.assert_not_called()
        build_image.assert_not_called()

    def test_list_does_not_require_container_engine(self):
        with redirect_stdout(StringIO()) as output, patch("sim_container.choose_engine") as engine:
            self.assertEqual(main(["list"]), 0)
        self.assertIn("Awaria", output.getvalue())
        engine.assert_not_called()

    def test_invalid_scenario_does_not_build(self):
        with patch("sim_container.choose_engine") as engine, patch("sim_container.build") as build_image:
            self.assertEqual(main(["run", "--scenario", "outage", "--duration", "10"]), 1)
        engine.assert_not_called()
        build_image.assert_not_called()

    def test_doctor_only_reads_engine_and_image(self):
        with redirect_stdout(StringIO()), patch("sim_container.subprocess.run", side_effect=[
                Mock(returncode=0), Mock(returncode=1)]) as invoke:
            self.assertEqual(doctor("docker"), 0)
        self.assertEqual([x.args[0] for x in invoke.call_args_list],
                         [["docker", "info"], ["docker", "image", "inspect", "ros-sim:local"]])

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

    def test_environment_passthrough(self):
        with patch("sim_container.subprocess.run", return_value=Mock(returncode=0)) as invoke:
            run_isolated("docker", environment="corridor")
        self.assertEqual(invoke.call_args_list[1].args[0][-2:], ["--environment", "corridor"])

    def test_benchmark_passthrough(self):
        with patch("sim_container.subprocess.run", return_value=Mock(returncode=0)) as invoke:
            run_isolated("docker", duration=90, benchmark=True)
        self.assertEqual(invoke.call_args_list[1].args[0][-1], "--benchmark")
        with self.assertRaises(ValueError):
            run_isolated("docker", duration=10, benchmark=True)

    def test_preview_passthrough(self):
        with patch("sim_container.subprocess.run", return_value=Mock(returncode=0)) as invoke:
            run_isolated("docker", preview=True)
        self.assertEqual(invoke.call_args_list[1].args[0][-1], "--preview")

    def test_profile_passthrough(self):
        with patch("sim_container.subprocess.run", return_value=Mock(returncode=0)) as invoke:
            run_isolated("docker", profile="navigation")
        self.assertEqual(invoke.call_args_list[1].args[0][-2:], ["--profile", "navigation"])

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
