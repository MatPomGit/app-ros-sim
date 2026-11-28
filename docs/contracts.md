# Kontrakt 0.1.0

CLI: ros-sim describe zwraca JSON schema_version=1 (scenariusz, wersje, topiki, ramki, kierunek mostu, synthetic). ros-sim run uruchamia lokalny proces symulatora i most, domain 1..232, partition 1..64 znaków alfanumerycznych lub underscore, duration 1..3600 s. Domyślna domena 87, headless. Kod 0 po normalnym zakończeniu, 1 po awarii, 2 dla błędów argumentów.

| ROS 2 topic | Typ |
| --- | --- |
| /monitor_sim/odom | nav_msgs/msg/Odometry |
| /monitor_sim/imu | sensor_msgs/msg/Imu |
| /tf | tf2_msgs/msg/TFMessage |

Ramki monitor_odom i monitor_base, współrzędne w SI, timestampy ROS/Gazebo. Nie są danymi fizycznymi. Gazebo Transport ma wewnętrzny topic /monitor_sim/cmd_vel, bez mostu z ROS. Model zachowuje nazwy z pierwszego testu dla kompatybilności. Python Simulator.start/close/start_bridge/stop_bridge/check/move to eksperymentalny interfejs orkiestracji. Schemat events szablonu nie opisuje komunikatów ROS.
