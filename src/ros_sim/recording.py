"""Opt-in bounded rosbag2 recording inside the simulation container."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from ros_sim.integrity import bag_inventory
from time import monotonic

ROOT = Path.home() / "experiment"
LIMIT = 512 * 1024 * 1024


class Recorder:
    def __init__(self, sim, contract, scenario, duration, outage):
        self.sim = sim
        self.contract = contract
        self.metadata = {"schema_version": 1, "status": "incomplete", "contract": contract,
                         "scenario": scenario, "requested_wall_s": duration,
                         "outage_seconds": outage, "soft_byte_limit": LIMIT,
                         "started_utc": datetime.now(timezone.utc).isoformat(),
                         "ros_domain_id": int(sim.env["ROS_DOMAIN_ID"])}
        self.process = None
        self.limit_reached = False
        self.next_check = 0.0
        self.report = None

    def write_manifest(self):
        temp = ROOT / ".manifest.tmp"
        temp.write_text(json.dumps(self.metadata, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temp.replace(ROOT / "manifest.json")

    def __enter__(self):
        if self.sim.env.get("ROS_SIM_ISOLATED") != "1":
            raise RuntimeError("Recording requires isolated simulation")
        ROOT.mkdir(mode=0o700, exist_ok=False)
        self.write_manifest()
        self.process = self.sim._spawn(["ros2", "bag", "record", "--storage", "sqlite3",
                                        "--output", str(ROOT / "bag"), "--topics",
                                        *self.contract["topics"]])
        return self

    def check(self):
        if self.process.poll() is not None:
            raise RuntimeError("rosbag2 stopped unexpectedly")
        now = monotonic()
        if now < self.next_check:
            return
        self.next_check = now + 0.5
        size = 0
        for path in (ROOT / "bag").rglob("*"):
            try:
                if path.is_file():
                    size += path.stat().st_size
            except FileNotFoundError:
                pass
        self.limit_reached = size >= LIMIT

    def finish(self, report):
        self.report = report

    def __exit__(self, exc_type, exc, tb):
        try:
            self.sim._stop(self.process)
            metadata = ROOT / "bag" / "metadata.yaml"
            valid = self.process.returncode == 0 and metadata.is_file()
            if valid:
                # Check that the closed bag can actually be opened and contains messages.
                from rosbag2_py import SequentialReader, StorageOptions, ConverterOptions
                reader = SequentialReader()
                reader.open(StorageOptions(uri=str(ROOT / "bag"), storage_id="sqlite3"),
                            ConverterOptions("", ""))
                valid = reader.has_next()
                del reader
            if valid:
                counts = dict.fromkeys(self.contract["topics"], 0)
                for database in sorted((ROOT / "bag").glob("*.db3")):
                    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
                        for name, count in db.execute(
                            "SELECT t.name, COUNT(m.id) FROM topics t "
                            "LEFT JOIN messages m ON m.topic_id=t.id GROUP BY t.id,t.name"
                        ):
                            if name in counts:
                                counts[name] += count
                self.metadata["message_counts"] = counts
                self.metadata["missing_topics"] = [name for name, count in counts.items() if not count]
                self.metadata["files"] = bag_inventory(ROOT)
            self.metadata.update(status="complete" if valid and self.report is not None and exc_type is None else "incomplete",
                                 termination="size_limit" if self.limit_reached else
                                 "operator_stop" if self.report and self.report["interrupted"] else
                                 "duration" if self.report else "error",
                                 report=self.report, recorder_exit=self.process.returncode)
        finally:
            self.write_manifest()
        if self.metadata["status"] != "complete" and exc_type is None:
            raise RuntimeError("Recording incomplete; inspect exported manifest")
