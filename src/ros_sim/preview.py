"""Bounded read-only preview of actual simulation topics; no host ROS imports."""
import base64
import json
import math
import struct
from time import monotonic

from ros_sim.profiles import SCAN, RGBD
from ros_sim.arm import JOINTS, JOINT_TOPIC, forward_kinematics

PREFIX = "ROS_SIM_PREVIEW "
WIDTH, HEIGHT = 80, 60
MAX_LINE = 48_000
STALE_SECONDS = 3.0
FIELDS = ("odom", "imu_z", "clock_s", "scan", "rgb", "depth", "arm")


def arm_state(msg):
    angles = dict(zip(msg.name, msg.position))
    if not all(joint in angles and math.isfinite(angles[joint]) for joint in JOINTS):
        return None
    q1, q2 = (float(angles[joint]) for joint in JOINTS)
    return [q1, q2, *forward_kinematics(q1, q2)]


def finite(value):
    return float(value) if math.isfinite(value) else None


def odometry(msg):
    p, q = msg.pose.pose.position, msg.pose.pose.orientation
    yaw = math.atan2(2 * (q.w*q.z + q.x*q.y), 1 - 2 * (q.y*q.y + q.z*q.z))
    values = [finite(p.x), finite(p.y), finite(yaw)]
    return values if all(x is not None for x in values) else None


def laser_scan(msg):
    if not 0 < len(msg.ranges) <= 8192:
        return None
    stride = max(1, math.ceil(len(msg.ranges) / 181))
    start, step = finite(msg.angle_min), finite(msg.angle_increment * stride)
    if start is None or step is None:
        return None
    ranges = [float(r) if math.isfinite(r) and 0 <= r <= 12 else None
              for r in msg.ranges[::stride]]
    return {"start": start, "step": step, "ranges": ranges}


def image_thumbnail(msg, depth=False):
    """Fixed-size nearest-neighbour preview, respecting row stride and endianness."""
    if depth and msg.encoding != "32FC1":
        return None
    if not depth and msg.encoding not in ("rgb8", "bgr8"):
        return None
    width, height, step = msg.width, msg.height, msg.step
    channels = 4 if depth else 3
    if not (1 <= width <= 4096 and 1 <= height <= 4096 and step >= width*channels
            and len(msg.data) == step*height):
        return None
    src = bytes(msg.data)
    out = bytearray()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            i = (y*height//HEIGHT)*step + (x*width//WIDTH)*channels
            if depth:
                d = struct.unpack_from(">f" if msg.is_bigendian else "<f", src, i)[0]
                out.append(round(255 - 254*d/10) if math.isfinite(d) and 0 <= d <= 10 else 0)
            else:
                pixel = src[i:i+3]
                out.extend(pixel[::-1] if msg.encoding == "bgr8" else pixel)
    return base64.b64encode(out).decode("ascii")


def encode(snapshot):
    line = PREFIX + json.dumps(snapshot, separators=(",", ":"), allow_nan=False)
    if len(line) > MAX_LINE:
        raise ValueError("Preview frame too large")
    return line


def decode(line):
    """Validate the bounded protocol before exposing data to the local UI."""
    if not line.startswith(PREFIX) or len(line) > MAX_LINE:
        raise ValueError("Invalid preview frame")
    obj = json.loads(line[len(PREFIX):])
    if not isinstance(obj, dict) or set(obj) != set(FIELDS):
        raise ValueError("Invalid preview fields")
    def numeric(x):
        return type(x) in (float, int) and math.isfinite(x)
    for name in ("imu_z", "clock_s"):
        if obj[name] is not None and not numeric(obj[name]):
            raise ValueError("Invalid scalar")
    odom = obj["odom"]
    if odom is not None and (not isinstance(odom, list) or len(odom) != 3 or not all(numeric(x) for x in odom)):
        raise ValueError("Invalid odometry")
    arm = obj["arm"]
    if arm is not None and (not isinstance(arm, list) or len(arm) != 4 or not all(numeric(x) for x in arm)):
        raise ValueError("Invalid arm state")
    scan = obj["scan"]
    if scan is not None:
        if (not isinstance(scan, dict) or set(scan) != {"start", "step", "ranges"} or
                not numeric(scan["start"]) or not numeric(scan["step"]) or
                not isinstance(scan["ranges"], list) or not 1 <= len(scan["ranges"]) <= 181 or
                any(x is not None and (not numeric(x) or not 0 <= x <= 12) for x in scan["ranges"])):
            raise ValueError("Invalid laser scan")
    for name, channels in (("rgb", 3), ("depth", 1)):
        value = obj[name]
        if value is not None and (not isinstance(value, str) or
                len(base64.b64decode(value, validate=True)) != WIDTH * HEIGHT * channels):
            raise ValueError("Invalid image")
    return obj


class Latest:
    def __init__(self, clock=monotonic):
        self.clock = clock
        self.values = {}

    def put(self, name, value):
        self.values[name] = (self.clock(), value)

    def snapshot(self):
        now = self.clock()
        return {key: self.values[key][1] if key in self.values and
                now-self.values[key][0] <= STALE_SECONDS else None for key in FIELDS}


class Preview:
    """Optional ROS 2 reader, using a private context and no background ROS thread."""
    def __init__(self, domain, profile):
        self.domain = domain
        self.profile = profile
        self.latest = Latest()
        self.next_output = 0.0
        self.context = self.node = self.executor = None

    def __enter__(self):
        import rclpy
        from rclpy.context import Context
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.signals import SignalHandlerOptions
        from rclpy.qos import QoSProfile, ReliabilityPolicy
        from nav_msgs.msg import Odometry
        from sensor_msgs.msg import Imu, LaserScan, Image, JointState
        from rosgraph_msgs.msg import Clock
        self.context = Context()
        try:
            rclpy.init(context=self.context, domain_id=self.domain,
                       signal_handler_options=SignalHandlerOptions.NO)
            self.node = rclpy.create_node("ros_sim_preview", context=self.context)
            self.executor = SingleThreadedExecutor(context=self.context)
            self.executor.add_node(self.node)
            qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT)
            def subscribe(kind, topic, key, convert):
                def callback(msg):
                    self.latest.put(key, convert(msg))
                self.node.create_subscription(kind, topic, callback, qos)
            if self.profile == "arm":
                subscribe(JointState, JOINT_TOPIC, "arm", arm_state)
            else:
                subscribe(Odometry, "/monitor_sim/odom", "odom", odometry)
                subscribe(Imu, "/monitor_sim/imu", "imu_z", lambda m: finite(m.linear_acceleration.z))
            subscribe(Clock, "/clock", "clock_s", lambda m: m.clock.sec + m.clock.nanosec/1e9)
            if self.profile in ("navigation", "perception"):
                subscribe(LaserScan, SCAN, "scan", laser_scan)
            if self.profile == "perception":
                subscribe(Image, RGBD + "/image", "rgb", image_thumbnail)
                subscribe(Image, RGBD + "/depth_image", "depth", lambda m: image_thumbnail(m, True))
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def tick(self, emit=True):
        for _ in range(12):
            self.executor.spin_once(timeout_sec=0)
        if emit and monotonic() >= self.next_output:
            print(encode(self.latest.snapshot()), flush=True)
            self.next_output = monotonic() + 1

    def __exit__(self, *exc):
        try:
            if self.executor is not None:
                self.executor.shutdown()
            if self.node is not None:
                self.node.destroy_node()
        finally:
            if self.context is not None and self.context.ok():
                self.context.try_shutdown()
