"""Validate real simulated joint motion and read-only ROS 2 state."""
import math
import os
from time import monotonic

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState

from ros_sim.arm import JOINT_TOPIC, JOINTS
from ros_sim.runtime import Simulator
from ros_sim.preview import Preview, arm_state


def main():
    assert os.environ.get("ROS_SIM_ISOLATED") == "1"
    rclpy.init()
    node = rclpy.create_node("ros_sim_arm_acceptance")
    states = []
    subscription = node.create_subscription(JointState, JOINT_TOPIC, states.append, qos_profile_sensor_data)
    try:
        with Simulator(domain=87, partition="ros_sim_arm", profile="arm") as sim, Preview(87, "arm") as preview:
            deadline = monotonic() + 35
            while not states and monotonic() < deadline:
                sim.check()
                rclpy.spin_once(node, timeout_sec=0.1)
            assert states and arm_state(states[-1]) is not None
            initial = arm_state(states[-1])
            deadline = monotonic() + 25
            next_command = 0
            reached = False
            while monotonic() < deadline:
                if monotonic() >= next_command:
                    sim.move_arm(0.6, -0.5)
                    next_command = monotonic() + 1
                preview.tick()
                rclpy.spin_once(node, timeout_sec=0.1)
                current = arm_state(states[-1])
                if current and abs(current[0]-0.6) < 0.1 and abs(current[1]+0.5) < 0.1:
                    reached = True
                    break
            assert reached, states[-1]
            assert abs(current[0]-initial[0]) > 0.2
            assert all(math.isfinite(v) for v in current)
            deadline = monotonic() + 5
            while preview.latest.snapshot()["arm"] is None and monotonic() < deadline:
                preview.tick()
            assert preview.latest.snapshot()["arm"] is not None
            print(f"PASS: arm joint states q={current[:2]}, calculated XY={current[2:]}")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
