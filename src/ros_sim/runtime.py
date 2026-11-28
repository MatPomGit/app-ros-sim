"""Local simulation supervisor, independent of ROS consumers."""
import argparse
from contextlib import nullcontext
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from ros_sim.profiles import WORLD, PROFILES, SCAN, RGBD, LIDAR_FRAME, CAMERA_FRAME, build_world, ENVIRONMENTS, resolve_environment
from time import monotonic, sleep
from ros_sim.arm import JOINTS, JOINT_TOPIC, LIMIT, LENGTHS

ODOM = "/monitor_sim/odom"
IMU = "/monitor_sim/imu"
TF = "/tf"
CLOCK = "/clock"
MOBILE_SCENARIOS = ("stationary", "straight", "arc", "outage")
ARM_SCENARIOS = ("stationary", "sweep", "outage")
SCENARIOS = (*MOBILE_SCENARIOS, "sweep")


def scenarios_for(profile):
    return ARM_SCENARIOS if profile == "arm" else MOBILE_SCENARIOS
BRIDGE_ARGS = [
    ODOM + "@nav_msgs/msg/Odometry[gz.msgs.Odometry",
    IMU + "@sensor_msgs/msg/Imu[gz.msgs.IMU",
    TF + "@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V",
    CLOCK + "@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
]


def describe(profile="basic", environment="auto"):
    if profile not in PROFILES:
        raise ValueError("Unknown robot profile")
    result = {"schema_version": 1, "scenario": "mobile-lab",
            "ros_distro": "jazzy", "gazebo": "harmonic",
            "topics": {ODOM: "nav_msgs/msg/Odometry", IMU: "sensor_msgs/msg/Imu",
                       TF: "tf2_msgs/msg/TFMessage", CLOCK: "rosgraph_msgs/msg/Clock"},
            "scenarios": list(scenarios_for(profile)),
            "frames": {"target": "monitor_odom", "source": "monitor_base"},
            "synthetic": True, "bridge_direction": "GZ_TO_ROS",
            "profile": profile, "profiles": list(PROFILES),
            "environment": resolve_environment(profile, environment), "environments": list(ENVIRONMENTS)}
    if profile == "arm":
        result.update(scenario="arm-lab", topics={CLOCK: "rosgraph_msgs/msg/Clock", JOINT_TOPIC: "sensor_msgs/msg/JointState"}, frames={}, joints=list(JOINTS), link_lengths_m=list(LENGTHS))
    if profile in ("navigation", "perception"):
        result["topics"].update({SCAN: "sensor_msgs/msg/LaserScan",
                                 "/tf_static": "tf2_msgs/msg/TFMessage"})
        result["frames"]["lidar"] = LIDAR_FRAME
    if profile == "perception":
        result["topics"].update({RGBD + "/image": "sensor_msgs/msg/Image",
                                 RGBD + "/depth_image": "sensor_msgs/msg/Image",
                                 RGBD + "/camera_info": "sensor_msgs/msg/CameraInfo"})
        result["frames"]["camera_optical"] = CAMERA_FRAME
    return result


class Simulator:
    """Owns Gazebo and bridge processes; never bridges ROS velocity commands."""
    def __init__(self, domain=87, partition="ros_sim", gui=False, profile="basic", environment="auto"):
        if profile not in PROFILES:
            raise ValueError("Unknown robot profile")
        self.profile = profile
        self.environment = resolve_environment(profile, environment)
        self.world_directory = None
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
        self.camera_bridge = None
        self.static_frames = []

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
            world = WORLD
            if self.profile != "basic" or self.environment != "open":
                self.world_directory = tempfile.TemporaryDirectory(prefix="ros-sim-world-")
                world = build_world(self.profile, self.world_directory.name, self.environment)
                if not self.gui and self.profile in ("navigation", "perception"):
                    flags.append("--headless-rendering")
                    self.env.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
            self.sim = self._spawn(["gz", "sim", *flags, "-r", str(world)])
            self.start_bridge()
            if self.profile in ("navigation", "perception"):
                self.static_frames.append(self._static_frame(LIDAR_FRAME, 0.22, 0.1))
            if self.profile == "perception":
                # Optical axes: z forward, x right, y down (REP-103).
                self.static_frames.append(self._static_frame(CAMERA_FRAME, 0.22, 0.18,
                                                             -math.pi / 2, -math.pi / 2))
        except BaseException:
            self.close()
            raise
        return self

    def start_bridge(self):
        if self.sim is None or self.sim.poll() is not None:
            raise RuntimeError("Simulator is not running")
        if self.bridge is not None:
            raise RuntimeError("Bridge already started")
        args = [BRIDGE_ARGS[-1], JOINT_TOPIC + "@sensor_msgs/msg/JointState[gz.msgs.Model"] if self.profile == "arm" else list(BRIDGE_ARGS)
        if self.profile in ("navigation", "perception"):
            args.append(SCAN + "@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan")
        self.bridge = self._spawn(["ros2", "run", "ros_gz_bridge", "parameter_bridge", *args])
        if self.profile == "perception":
            # Separate bridge so only camera messages receive the optical frame override.
            camera_args = [RGBD + "/image@sensor_msgs/msg/Image[gz.msgs.Image",
                           RGBD + "/depth_image@sensor_msgs/msg/Image[gz.msgs.Image",
                           RGBD + "/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo"]
            try:
                self.camera_bridge = self._spawn(
                    ["ros2", "run", "ros_gz_bridge", "parameter_bridge", *camera_args,
                     "--ros-args", "-r", "__node:=ros_sim_camera_bridge",
                     "-p", "override_frame_id:=" + CAMERA_FRAME])
            except BaseException:
                self.stop_bridge()
                raise

    def _static_frame(self, frame, x, z, roll=0.0, yaw=0.0):
        return self._spawn(["ros2", "run", "tf2_ros", "static_transform_publisher",
                            "--x", str(x), "--y", "0", "--z", str(z),
                            "--roll", str(roll), "--pitch", "0", "--yaw", str(yaw),
                            "--frame-id", "monitor_base", "--child-frame-id", frame,
                            "--ros-args", "-r", "__node:=ros_sim_static_" +
                            ("lidar" if frame == LIDAR_FRAME else "camera")])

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
        try:
            if self.camera_bridge is not None:
                self._stop(self.camera_bridge)
                self.camera_bridge = None
        finally:
            self._stop(self.bridge)
            self.bridge = None

    def close(self):
        try:
            self.stop_bridge()
        finally:
            try:
                for process in self.static_frames:
                    self._stop(process)
                self.static_frames.clear()
                self._stop(self.sim)
            finally:
                self.sim = None
                if self.world_directory is not None:
                    self.world_directory.cleanup()
                    self.world_directory = None

    def check(self, bridge_required=True):
        processes = [("Gazebo", self.sim)]
        if bridge_required:
            processes.append(("bridge", self.bridge))
            if self.profile == "perception":
                processes.append(("camera bridge", self.camera_bridge))
        processes.extend(("static TF", proc) for proc in self.static_frames)
        for name, proc in processes:
            if proc is None or proc.poll() is not None:
                raise RuntimeError(f"{name} stopped")

    def move(self, speed=0.2, angular=0.0):
        """Synthetic velocity only, explicitly restricted to isolated test runtime."""
        if self.profile == "arm":
            raise RuntimeError("Mobile motion is unavailable for arm profile")
        if self.env.get("ROS_SIM_ISOLATED") != "1":
            raise RuntimeError("Motion scenario requires an isolated simulation environment")
        if not math.isfinite(speed) or not -0.5 <= speed <= 0.5:
            raise ValueError("Synthetic speed out of range")
        if not math.isfinite(angular) or not -1.0 <= angular <= 1.0:
            raise ValueError("Synthetic angular speed out of range")
        self.check()
        subprocess.run(["gz", "topic", "-t", "/monitor_sim/cmd_vel", "-m",
                        "gz.msgs.Twist", "-p", f"linear: {{x: {speed}}} angular: {{z: {angular}}}"],
                       env=self.env, check=True, timeout=10,
                       stdout=sys.stderr, stderr=sys.stderr)

    def move_arm(self, q1, q2):
        if self.profile != "arm" or self.env.get("ROS_SIM_ISOLATED") != "1":
            raise RuntimeError("Arm motion requires the isolated arm profile")
        if not all(math.isfinite(q) and abs(q) <= LIMIT for q in (q1, q2)):
            raise ValueError("Joint position outside limits")
        self.check()
        for joint, angle in zip(JOINTS, (q1, q2)):
            subprocess.run(["gz", "topic", "-t", f"/monitor_sim/arm/{joint}/position",
                            "-m", "gz.msgs.Double", "-p", f"data: {angle}"],
                           env=self.env, check=True, timeout=10,
                           stdout=sys.stderr, stderr=sys.stderr)

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.close()


def validate_scenario(scenario, duration, outage_seconds=5, profile="basic"):
    if profile not in PROFILES or scenario not in scenarios_for(profile) or not 1 <= duration <= 3600:
        raise ValueError("Invalid scenario or duration")
    if not 1 <= outage_seconds <= 60:
        raise ValueError("Outage must last 1..60 seconds")
    if scenario == "outage" and duration < outage_seconds + 20:
        raise ValueError("Outage scenario requires at least outage duration + 20 seconds")
    if scenario in ("straight", "arc", "sweep") and duration < 5:
        raise ValueError("Motion scenario requires at least 5 seconds")


def run_scenario(sim, scenario, duration, outage_seconds=5, should_stop=lambda: False,
                 clock=monotonic, delay=sleep, on_tick=lambda: None):
    """Use wall time for control even if the simulation clock is unavailable."""
    arm = getattr(sim, "profile", None) == "arm"
    validate_scenario(scenario, duration, outage_seconds, "arm" if arm else "basic")
    if scenario != "stationary" and sim.env.get("ROS_SIM_ISOLATED") != "1":
        raise RuntimeError("Motion or fault requires an isolated simulation environment")
    started = clock()
    next_command = started + 3
    outage_at = started + 8
    restart_at = None
    recovered = False
    events = []

    def event(kind):
        item = {"event": kind, "elapsed_wall_s": round(clock() - started, 3)}
        events.append(item)
        print(json.dumps(item), flush=True)

    while not should_stop() and clock() - started < duration:
        now = clock()
        sim.check(bridge_required=restart_at is None)
        if scenario == "outage" and not recovered:
            if restart_at is None and now >= outage_at:
                sim.stop_bridge()
                event("bridge_stopped")
                restart_at = clock() + outage_seconds
            elif restart_at is not None and now >= restart_at:
                sim.start_bridge()
                event("bridge_restarted")
                restart_at = None
                recovered = True
        if restart_at is None and now >= next_command:
            if arm and scenario == "sweep":
                phase = (now - started) * 0.5
                sim.move_arm(0.8 * math.sin(phase), 0.6 * math.cos(phase))
                next_command = clock() + 0.5
            elif not arm and scenario in ("straight", "arc", "outage"):
                sim.move(0.2, 0.35 if scenario == "arc" else 0.0)
                next_command = clock() + 1
        on_tick()
        delay(0.1)
    if scenario == "outage" and not recovered and not should_stop():
        raise RuntimeError("Outage did not complete before deadline")
    return {"scenario": scenario, "elapsed_wall_s": round(clock() - started, 3),
            "interrupted": should_stop(), "events": events}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    describe_parser = commands.add_parser("describe")
    describe_parser.add_argument("--profile", choices=PROFILES, default="basic")
    describe_parser.add_argument("--environment", choices=ENVIRONMENTS, default="auto")
    run = commands.add_parser("run")
    run.add_argument("--profile", choices=PROFILES, default="basic")
    run.add_argument("--environment", choices=ENVIRONMENTS, default="auto")
    run.add_argument("--record", action="store_true", help="Record a bounded rosbag2 experiment")
    run.add_argument("--domain", type=int, default=87)
    run.add_argument("--partition", default="ros_sim")
    run.add_argument("--duration", type=int, default=60)
    run.add_argument("--gui", action="store_true")
    run.add_argument("--preview", action="store_true", help="Read-only local preview stream")
    run.add_argument("--benchmark", action="store_true", help="Measure container resources and signal availability")
    mode = run.add_mutually_exclusive_group()
    mode.add_argument("--motion", action="store_true", help="Alias for straight scenario")
    mode.add_argument("--scenario", choices=SCENARIOS, default="stationary")
    run.add_argument("--outage-seconds", type=int, default=5)
    args = parser.parse_args(argv)
    if args.command == "describe":
        print(json.dumps(describe(args.profile, args.environment), indent=2))
        return 0
    scenario = "straight" if args.motion else args.scenario
    try:
        validate_scenario(scenario, args.duration, args.outage_seconds, args.profile)
    except ValueError as exc:
        parser.error(str(exc))
    if args.record and args.duration > 300:
        parser.error("Recording duration must not exceed 300 seconds")
    if args.benchmark and args.duration < 30:
        parser.error("Benchmark requires at least 30 seconds")
    if (scenario != "stationary" or args.preview or args.record or args.benchmark) and os.environ.get("ROS_SIM_ISOLATED") != "1":
        parser.error("Motion, outage and preview require isolated simulation")
    try:
        # Cooperatively stop on SIGINT/SIGTERM, including during child shutdown.
        stopped = False
        def request_stop(signum, frame):
            nonlocal stopped
            stopped = True
        previous = {sig: signal.signal(sig, request_stop) for sig in (signal.SIGINT, signal.SIGTERM)}
        try:
            with Simulator(args.domain, args.partition, args.gui, args.profile, args.environment) as sim:
                from ros_sim.preview import Preview
                context = Preview(args.domain, args.profile) if args.preview or args.benchmark else nullcontext(None)
                from ros_sim.recording import Recorder
                recording = Recorder(sim, describe(args.profile, args.environment), scenario,
                                     args.duration, args.outage_seconds) if args.record else nullcontext(None)
                with recording as recorder, context as preview:
                    from ros_sim.benchmark import Benchmark
                    benchmark = Benchmark(args.profile) if args.benchmark else None
                    def tick():
                        if recorder:
                            recorder.check()
                        if preview:
                            preview.tick(emit=args.preview)
                        if benchmark:
                            benchmark.observe(preview.latest.snapshot())
                    report = run_scenario(sim, scenario, args.duration, args.outage_seconds,
                                          should_stop=lambda: stopped or bool(recorder and recorder.limit_reached),
                                          on_tick=tick)
                    if recorder:
                        recorder.finish(report)
                    if benchmark:
                        metrics = benchmark.report(report["interrupted"])
                        metrics["scenario"] = scenario
                        metrics["environment"] = sim.environment
                        print("ROS_SIM_BENCHMARK " + json.dumps(metrics, allow_nan=False), flush=True)
                print(json.dumps(report), flush=True)
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"ROS Sim: {exc}", file=sys.stderr)
        return 1
    return 0
