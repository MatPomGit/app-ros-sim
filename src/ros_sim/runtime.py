"""Local simulation supervisor, independent of ROS consumers."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
from time import monotonic, sleep

WORLD = Path(__file__).parent / "worlds" / "monitor_lab.sdf"
ODOM = "/monitor_sim/odom"
IMU = "/monitor_sim/imu"
TF = "/tf"
BRIDGE_ARGS = [
    ODOM + "@nav_msgs/msg/Odometry[gz.msgs.Odometry",
    IMU + "@sensor_msgs/msg/Imu[gz.msgs.IMU",
    TF + "@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V",
]


def describe():
    return {"schema_version": 1, "scenario": "mobile-lab",
            "ros_distro": "jazzy", "gazebo": "harmonic",
            "topics": {ODOM: "nav_msgs/msg/Odometry", IMU: "sensor_msgs/msg/Imu",
                       TF: "tf2_msgs/msg/TFMessage"},
            "frames": {"target": "monitor_odom", "source": "monitor_base"},
            "synthetic": True, "bridge_direction": "GZ_TO_ROS"}


class Simulator:
    """Owns Gazebo and bridge processes; never bridges ROS velocity commands."""
    def __init__(self, domain=87, partition="ros_sim", gui=False):
        if type(domain) is not int or not 1 <= domain <= 232:
            raise ValueError("Choose a dedicated ROS domain (1..232)")
        if not re.fullmatch(r"[A-Za-z0-9_]{1,64}", partition):
            raise ValueError("Invalid Gazebo partition")
        self.env = os.environ.copy()
        self.env.update(ROS_DOMAIN_ID=str(domain), ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",
                        GZ_PARTITION=partition)
        self.gui = gui
        self.sim = None
        self.bridge = None

    def _spawn(self, args):
        return subprocess.Popen(args, env=self.env, start_new_session=True,
                                stdout=sys.stderr, stderr=sys.stderr)

    def start(self):
        if self.sim is not None:
            raise RuntimeError("Simulation already started")
        if os.name != "posix" or self.env.get("ROS_DISTRO") != "jazzy":
            raise RuntimeError("Requires sourced ROS 2 Jazzy on Linux")
        if not shutil.which("gz") or not shutil.which("ros2"):
            raise RuntimeError("Gazebo and ROS 2 CLI required")
        try:
            flags = [] if self.gui else ["-s"]
            self.sim = self._spawn(["gz", "sim", *flags, "-r", str(WORLD)])
            self.start_bridge()
        except BaseException:
            self.close()
            raise
        return self

    def start_bridge(self):
        if self.sim is None or self.sim.poll() is not None:
            raise RuntimeError("Simulator is not running")
        if self.bridge is not None:
            raise RuntimeError("Bridge already started")
        self.bridge = self._spawn(["ros2", "run", "ros_gz_bridge", "parameter_bridge", *BRIDGE_ARGS])

    @staticmethod
    def _stop(proc):
        if proc is None or proc.poll() is not None:
            return
        try:
            os.killpg(proc.pid, signal.SIGINT)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait(timeout=5)

    def stop_bridge(self):
        self._stop(self.bridge)
        self.bridge = None

    def close(self):
        try:
            self.stop_bridge()
        finally:
            self._stop(self.sim)
            self.sim = None

    def check(self):
        for name, proc in (("Gazebo", self.sim), ("bridge", self.bridge)):
            if proc is None or proc.poll() is not None:
                raise RuntimeError(f"{name} stopped")

    def move(self, speed=0.2):
        """Synthetic velocity only, explicitly restricted to isolated test runtime."""
        if self.env.get("ROS_SIM_ISOLATED") != "1":
            raise RuntimeError("Motion scenario requires an isolated simulation environment")
        if not math.isfinite(speed) or not -0.5 <= speed <= 0.5:
            raise ValueError("Synthetic speed out of range")
        self.check()
        subprocess.run(["gz", "topic", "-t", "/monitor_sim/cmd_vel", "-m",
                        "gz.msgs.Twist", "-p", f"linear: {{x: {speed}}}"],
                       env=self.env, check=True, timeout=10,
                       stdout=sys.stderr, stderr=sys.stderr)

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("describe")
    run = commands.add_parser("run")
    run.add_argument("--domain", type=int, default=87)
    run.add_argument("--partition", default="ros_sim")
    run.add_argument("--duration", type=int, default=60)
    run.add_argument("--gui", action="store_true")
    run.add_argument("--motion", action="store_true", help="Isolated synthetic motion only")
    args = parser.parse_args(argv)
    if args.command == "describe":
        print(json.dumps(describe(), indent=2))
        return 0
    if not 1 <= args.duration <= 3600:
        parser.error("Duration must be between 1 and 3600 seconds")
    if args.motion and os.environ.get("ROS_SIM_ISOLATED") != "1":
        parser.error("Motion requires isolated simulation")
    try:
        # Cooperatively stop on SIGINT/SIGTERM, including during child shutdown.
        stopped = False
        def request_stop(signum, frame):
            nonlocal stopped
            stopped = True
        previous = {sig: signal.signal(sig, request_stop) for sig in (signal.SIGINT, signal.SIGTERM)}
        try:
            with Simulator(args.domain, args.partition, args.gui) as sim:
                deadline = monotonic() + args.duration
                next_command = monotonic() + 3
                while not stopped and monotonic() < deadline:
                    sim.check()
                    if args.motion and monotonic() >= next_command:
                        sim.move()
                        next_command = monotonic() + 1
                    sleep(0.1)
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"ROS Sim: {exc}", file=sys.stderr)
        return 1
    return 0
