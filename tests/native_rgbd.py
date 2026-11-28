"""Read actual camera outputs and optical TF in the isolated Harmonic container."""
import math
import os
import struct
from time import monotonic

import rclpy
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import Image, CameraInfo
from tf2_ros import Buffer, TransformListener

from ros_sim.runtime import Simulator
from ros_sim.profiles import RGBD, CAMERA_FRAME
from ros_sim.preview import Preview, encode, decode


def main():
    assert os.environ.get("ROS_SIM_ISOLATED") == "1"
    rclpy.init()
    node = rclpy.create_node("ros_sim_rgbd_acceptance")
    buffer = Buffer()
    listener = TransformListener(buffer, node)
    images, depths, info = [], [], []
    subscriptions = [
        node.create_subscription(Image, RGBD + "/image", images.append, qos_profile_sensor_data),
        node.create_subscription(Image, RGBD + "/depth_image", depths.append, qos_profile_sensor_data),
        node.create_subscription(CameraInfo, RGBD + "/camera_info", info.append, qos_profile_sensor_data),
    ]
    try:
        with Simulator(domain=87, partition="ros_sim_rgbd", profile="perception") as sim, Preview(87, "perception") as preview:
            deadline = monotonic() + 90
            while not (images and depths and info and buffer.can_transform("monitor_base", CAMERA_FRAME, Time())) and monotonic() < deadline:
                sim.check()
                preview.tick()
                rclpy.spin_once(node, timeout_sec=0.25)
            assert images and depths and info, "RGB-D topics missing"
            rgb, depth, camera = images[-1], depths[-1], info[-1]
            for message in (rgb, depth, camera):
                assert (message.width, message.height) == (320, 240)
                assert message.header.frame_id == CAMERA_FRAME, message.header.frame_id
            assert rgb.encoding in ("rgb8", "bgr8"), rgb.encoding
            assert len(rgb.data) == rgb.step * rgb.height
            assert depth.encoding == "32FC1", depth.encoding
            assert len(depth.data) == depth.step * depth.height
            offset = 120 * depth.step + 160 * 4
            value = struct.unpack_from(">f" if depth.is_bigendian else "<f", bytes(depth.data), offset)[0]
            assert math.isfinite(value) and 1.4 < value < 2.1, value
            assert camera.k[0] > 0 and camera.k[4] > 0
            tf = buffer.lookup_transform("monitor_base", CAMERA_FRAME, Time()).transform
            assert abs(tf.translation.x - 0.22) < 1e-6
            assert abs(tf.translation.z - 0.18) < 1e-6
            assert abs(abs(tf.rotation.x) - 0.5) < 1e-6
            assert abs(abs(tf.rotation.y) - 0.5) < 1e-6
            assert abs(abs(tf.rotation.z) - 0.5) < 1e-6
            assert abs(abs(tf.rotation.w) - 0.5) < 1e-6
            deadline = monotonic() + 15
            while not all(preview.latest.snapshot()[key] is not None for key in ("odom", "scan", "rgb", "depth")) and monotonic() < deadline:
                preview.tick()
                rclpy.spin_once(node, timeout_sec=0.1)
            assert all(preview.latest.snapshot()[key] is not None for key in ("odom", "scan", "rgb", "depth"))
            assert decode(encode(preview.latest.snapshot()))["rgb"]
            print(f"PASS: RGB-D 320x240, depth={value:.3f} m, camera intrinsics and optical TF")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
