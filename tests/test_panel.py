"""Local HTTP and launcher validation, no container engine needed."""
from pathlib import Path
import http.client
import json
import sys
import threading
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sim_panel import Panel, Job, command_for


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.job = Mock()
        self.job.snapshot.return_value = {"active": False, "stopping": False, "code": None,
                                          "action": None, "log": ""}
        self.server = Panel(self.job)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 3)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    def authorized(self):
        return {"Content-Type": "application/json", "Origin": self.server.origin,
                "X-ROS-Sim-Token": self.server.token}

    def test_page_and_local_host(self):
        code, page = self.request("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn(b"Uruchom symulacj", page)
        self.assertIn(self.server.token.encode(), page)
        self.assertEqual(self.request("GET", "/", headers={"Host": "evil.invalid"})[0], 403)

    def test_no_cross_origin_or_unauthenticated_operations(self):
        headers = self.authorized()
        headers["Origin"] = "https://evil.invalid"
        self.assertEqual(self.request("POST", "/api/start", "{}", headers)[0], 403)
        self.assertEqual(self.request("POST", "/api/stop", "{}")[0], 403)
        self.job.start.assert_not_called()
        self.job.stop.assert_not_called()

    def test_validated_start_and_stop(self):
        headers = self.authorized()
        code, _ = self.request("POST", "/api/start",
                               json.dumps({"scenario": "arc", "duration": 120}), headers)
        self.assertEqual(code, 200)
        self.assertIn("arc", self.job.start.call_args.args[1])
        self.assertIn("--preview", self.job.start.call_args.args[1])
        self.assertEqual(self.request("POST", "/api/stop", "{}", headers)[0], 200)
        self.job.stop.assert_called_once()

    def test_invalid_configuration(self):
        self.assertEqual(self.request("POST", "/api/start",
                                      '{"scenario":"outage","duration":10}', self.authorized())[0], 400)
        self.job.start.assert_not_called()
        with self.assertRaises(ValueError):
            command_for("start", {"duration": True})
        with self.assertRaises(ValueError):
            command_for("start", {"engine": "sh"})
        with self.assertRaises(ValueError):
            command_for("start", {"profile": "../unknown"})
        self.assertIn("navigation", command_for("start", {"profile": "navigation"}))
        self.assertIn("--record", command_for("start", {"record": True, "environment": "corridor"}))
        self.assertIn("sweep", command_for("start", {"profile": "arm", "scenario": "sweep"}))
        with self.assertRaises(ValueError):
            command_for("start", {"profile": "arm", "scenario": "arc"})
        with self.assertRaises(ValueError):
            command_for("start", {"record": True, "duration": 301})

    def test_exit_refuses_active_job(self):
        self.job.snapshot.return_value = {"active": True}
        self.assertEqual(self.request("POST", "/api/exit", "{}", self.authorized())[0], 400)
        self.assertFalse(self.server.exit_requested)


class JobTests(unittest.TestCase):
    def test_single_operation_and_stop_idempotent(self):
        job = Job()
        job.process = Mock()
        with self.assertRaises(RuntimeError):
            job.start("doctor", ["not-executed"])
        job.stop()
        job.stop()
        job.process.send_signal.assert_called_once()
        self.assertTrue(job.snapshot()["stopping"])

    def test_real_child_log_and_completion(self):
        job = Job()
        job.start("doctor", [sys.executable, "-u", "-c", "print('ready')"])
        job.reader.join(5)
        self.assertFalse(job.reader.is_alive())
        self.assertEqual(job.snapshot()["code"], 0)
        self.assertIn("ready", job.snapshot()["log"])
