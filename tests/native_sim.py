"""Actual headless Harmonic/Jazzy smoke independent of lib-ros and Monitor."""
import math
import os
from time import monotonic

import rclpy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu
from tf2_msgs.msg import TFMessage
from rclpy.qos import qos_profile_sensor_data

from ros_sim.runtime import Simulator, ODOM, IMU, TF


def main():
    assert os.environ.get("ROS_SIM_ISOLATED") == "1"
    rclpy.init()
    node = rclpy.create_node("ros_sim_acceptance")
    odom, imu, tf = [], [], []
    subscriptions = [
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
            wait(lambda: bool(odom and imu and tf), 45)
            baseline = odom[-1]
            deadline = monotonic() + 15
            next_move = 0
            while monotonic() < deadline:
                if monotonic() >= next_move:
                    sim.move()
                    next_move = monotonic() + 1
                rclpy.spin_once(node, timeout_sec=0.1)
            assert len(odom) >= 30 and max(abs(x - baseline) for x in odom) > 0.05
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
