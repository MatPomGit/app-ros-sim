# Komponenty

`src/ros_sim/runtime.py`: CLI i supervisor, jawne zarządzanie procesami i domeną. `src/ros_sim/worlds/monitor_lab.sdf`: model różnicowy i sensory. ros_gz_bridge: standardowy most odczytowy. `tests/native_sim.py`: odbiór przez rclpy, niezależny od konsumentów. `tests/test_sim.py`: kontrakt i lifecycle bez ROS. Model SDF jest zasobem wheel.
