"""Verify the actual Gazebo rendering sensor, not synthetic range fixtures."""
import math
import os
from time import monotonic

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformListener
from rclpy.time import Time

from ros_sim.runtime import Simulator
from ros_sim.profiles import SCAN


def main():
    assert os.environ.get("ROS_SIM_ISOLATED") == "1"
    rclpy.init()
    node = rclpy.create_node("ros_sim_lidar_acceptance")
    scans = []
    buffer = Buffer()
    listener = TransformListener(buffer, node)
    subscription = node.create_subscription(LaserScan, SCAN, scans.append, qos_profile_sensor_data)
    try:
        with Simulator(domain=87, partition="ros_sim_lidar", profile="navigation") as sim:
            deadline = monotonic() + 75
            while len(scans) < 3 and monotonic() < deadline:
                sim.check()
                rclpy.spin_once(node, timeout_sec=0.25)
            assert len(scans) >= 3, "LiDAR did not publish"
            scan = scans[-1]
            assert len(scan.ranges) == 181, len(scan.ranges)
            assert abs(scan.angle_min + math.pi / 2) < 0.02
            assert abs(scan.angle_max - math.pi / 2) < 0.02
            assert 0.11 <= scan.range_min <= 0.13
            assert 11.9 <= scan.range_max <= 12.1
            front = scan.ranges[90]
            assert math.isfinite(front) and 1.4 < front < 2.1, front
            deadline = monotonic() + 10
            while not buffer.can_transform("monitor_base", scan.header.frame_id, Time()) and monotonic() < deadline:
                rclpy.spin_once(node, timeout_sec=0.1)
            transform = buffer.lookup_transform("monitor_base", scan.header.frame_id, Time())
            assert abs(transform.transform.translation.x - 0.22) < 1e-6
            assert abs(transform.transform.translation.z - 0.1) < 1e-6
            print(f"PASS: actual LiDAR {len(scan.ranges)} beams, front wall {front:.3f} m, frame={scan.header.frame_id}")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
