"""Actual headless Harmonic/Jazzy smoke independent of lib-ros and Monitor."""
import math
import os
import json
import resource
from time import monotonic

import rclpy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu
from tf2_msgs.msg import TFMessage
from rosgraph_msgs.msg import Clock
from rclpy.qos import qos_profile_sensor_data

from ros_sim.runtime import Simulator, ODOM, IMU, TF, CLOCK


def main():
    assert os.environ.get("ROS_SIM_ISOLATED") == "1"
    rclpy.init()
    node = rclpy.create_node("ros_sim_acceptance")
    odom, imu, tf, clocks = [], [], [], []
    subscriptions = [
        node.create_subscription(Clock, CLOCK, lambda msg: clocks.append(msg.clock.sec * 10**9 + msg.clock.nanosec), qos_profile_sensor_data),
        node.create_subscription(Odometry, ODOM, lambda msg: odom.append(msg.pose.pose.position.x), qos_profile_sensor_data),
        node.create_subscription(Imu, IMU, lambda msg: imu.append(msg.linear_acceleration.z), qos_profile_sensor_data),
        node.create_subscription(TFMessage, TF, lambda msg: tf.extend(t.child_frame_id for t in msg.transforms), qos_profile_sensor_data),
    ]
    def wait(predicate, seconds):
        deadline = monotonic() + seconds
        while not predicate() and monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
        assert predicate(), "Timed out waiting for simulation data"

    try:
        with Simulator(domain=87, partition="ros_sim_ci") as sim:
            wait(lambda: bool(odom and imu and tf and clocks), 45)
            baseline = odom[-1]
            started = monotonic()
            start_count = len(odom)
            deadline = started + 30
            next_move = 0
            while monotonic() < deadline:
                if monotonic() >= next_move:
                    sim.move(0.2, 0.35)
                    next_move = monotonic() + 1
                rclpy.spin_once(node, timeout_sec=0.1)
            elapsed = monotonic() - started
            assert len(odom) - start_count >= 30 and max(abs(x - baseline) for x in odom) > 0.05
            assert clocks[-1] > clocks[0] and all(a <= b for a, b in zip(clocks, clocks[1:]))
            print(json.dumps({"elapsed_wall_s": elapsed, "odom_callbacks_per_s": (len(odom)-start_count)/elapsed,
                              "clock_span_s": (clocks[-1]-clocks[0])/1e9,
                              "peak_test_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}), flush=True)
            assert all(math.isfinite(x) for x in imu)
            assert "monitor_base" in tf
            sim.stop_bridge()
            wait(lambda: node.count_publishers(ODOM) == 0, 15)
            count = len(odom)
            sim.start_bridge()
            wait(lambda: len(odom) > count and node.count_publishers(ODOM) > 0, 30)
            print(f"PASS: odometry={len(odom)}, imu={len(imu)}, tf={len(tf)}, bridge restart")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
