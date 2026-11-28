# Kontrakt 0.1.0

CLI: ros-sim describe zwraca JSON schema_version=1 (scenariusz, wersje, topiki, ramki, kierunek mostu, synthetic). ros-sim run uruchamia lokalny proces symulatora i most, domain 1..232, partition 1..64 znaków alfanumerycznych lub underscore, duration 1..3600 s. Domyślna domena 87, headless. Kod 0 po normalnym zakończeniu, 1 po awarii, 2 dla błędów argumentów.

| ROS 2 topic | Typ |
| --- | --- |
| /monitor_sim/odom | nav_msgs/msg/Odometry |
| /monitor_sim/imu | sensor_msgs/msg/Imu |
| /tf | tf2_msgs/msg/TFMessage |
| /clock | rosgraph_msgs/msg/Clock |

Ramki monitor_odom i monitor_base, współrzędne w SI, timestampy ROS/Gazebo. Nie są danymi fizycznymi. Gazebo Transport ma wewnętrzny topic /monitor_sim/cmd_vel, bez mostu z ROS. Model zachowuje nazwy z pierwszego testu dla kompatybilności. Python Simulator.start/close/start_bridge/stop_bridge/check/move to eksperymentalny interfejs orkiestracji. Schemat events szablonu nie opisuje komunikatów ROS.

Scenariusze stationary (domyślny), straight (alias --motion), arc (0.2 m/s, 0.35 rad/s), outage (zatrzymanie mostu po 8 s, restart po --outage-seconds, zakres 1..60 s). Outage wymaga czasu >= długość awarii + 20 s; ruch minimum 5 s. Sterowanie używa czasu monotonicznego hosta, nie /clock. Podczas awarii Gazebo działa dalej; czas ROS 2 przestaje napływać. To awaria całego mostu, nie pojedynczego sensora ani model utraty pakietów. JSON na stdout raportuje rzeczywiste czasy operacji (nie dowód dostarczenia danych). Ruch i awarie tylko w izolowanym środowisku. Most zegara zgodny z https://github.com/gazebosim/ros_gz/blob/ros2/ros_gz_bridge/README.md.

Launcher hosta: bez argumentów w terminalu otwiera menu, `menu` wymusza wybór, `list` wyświetla scenariusze bez dostępu do silnika, `doctor` tylko sprawdza silnik i obraz. `run` zachowuje tryb nieinteraktywny, `build` buduje obraz. Przerwanie/anulowanie przed build nie tworzy zasobów. Bez terminala i argumentów zwracana jest pomoc oraz kod 2.

Profile: basic (domyślny) pozostaje zgodny z wcześniejszym kontraktem. navigation dodaje /monitor_sim/scan (sensor_msgs/msg/LaserScan, 181 wiązek, zakres kątowy ±90°, 0.12–12 m, nominalnie 10 Hz) i trzy ściany. Gazebo generuje pomiar na podstawie geometrii, nie z losowej tablicy. Statyczna transformacja monitor_base → monitor_robot/base_link/navigation_lidar odpowiada pozie sensora (x=0.22 m, z=0.10 m). `describe --profile navigation` zwraca dodatkowy topic; `run --profile navigation` wybiera profil. Panel przeglądarkowy również przyjmuje pole profile.

Profil perception rozszerza navigation o sensor rgbd_camera, 320 × 240, nominalnie 5 Hz, FOV 60°, głębia 0.1–10 m. Topiki /monitor_sim/rgbd/image i /depth_image (Image) oraz /camera_info (CameraInfo), ramka monitor_camera_optical (REP-103). Osobny most kamery wymusza ramkę optyczną, transformacja statyczna od monitor_base: x=0.22, z=0.18 m, roll/yaw -π/2. Awaria zatrzymuje oba mosty; lokalne TF statyczne pozostają dostępne. Nie deklarujemy synchronizacji sprzętowej, chmury punktów ani kalibracji fizycznej. Referencja: https://github.com/gazebosim/ros_gz/blob/ros2/ros_gz_sim_demos/config/rgbd_camera_bridge.yaml.

Podgląd opcjonalny: --preview w izolowanym kontenerze, wyłącznie subskrypcje ROS 2, maks. około 1 ramki/s. Protokół stdout ROS_SIM_PREVIEW z JSON, limit 48 kB; odometria XY/yaw, IMU z, czas /clock, skan do 181 wartości i miniatury 80 × 60 RGB/głębi (base64). Próbka starsza niż 3 s czasu monotonicznego jest null. Panel przechowuje tylko ostatnią ramkę, oddziela stderr, nie publikuje DDS i nie archiwizuje danych. Głębia: jasność 255 blisko, 1 daleko, 0 brak pomiaru; nie jest to pełny obraz badawczy.

Środowiska: auto (basic → open, pozostałe → room), open (pusta podłoga), room (trzy ściany), corridor (dwie ściany boczne i ściana końcowa). Niezależne od profilu sensorów; --environment. Zapis --record: rosbag2 SQLite3, wszystkie topiki opisanego profilu, pełne komunikaty, maks. 300 s, miękki limit 512 MiB (możliwe przekroczenie między kontrolami i finalizacją). Po zamknięciu bag sprawdzany przez SequentialReader, co najmniej jedna wiadomość; manifest zawiera kontrakt, scenariusz, domenę, czas i status. Nie potwierdza kompletności każdego topicu ani synchronizacji. Host kopiuje zapis do build/experiments/<id>; brak eksportu zachowuje kontener do odzyskania. Nie ma automatycznego usuwania danych eksperymentalnych.

Profil arm: stacjonarny manipulator planarny 2R, długości 0.35 i 0.30 m, zakres przegubów ±1.57 rad. Topiki /monitor_sim/joint_states (JointState), /clock. Brak odometrii, kamery, LiDAR i TF ramienia. Scenariusze stationary, sweep, outage (bez ruchu podczas awarii). Lokalne polecenia Gazebo Transport do regulatorów pozycji, brak mostu komend ROS → Gazebo. Podgląd arm=[q1,q2,x,y], kąty w radianach, XY końcówki w metrach z kinematyki prostej względem osi pierwszego przegubu, nie niezależny pomiar położenia. Brak chwytaka, IK, MoveIt i walidacji fizycznej. Referencja mostu: https://gazebosim.org/docs/harmonic/ros2_interop/.

Tryb --benchmark (min. 30 s, maks. 3600 s) włącza odczyt podglądu bez drukowania miniatur, jeśli nie wybrano --preview. JSON ROS_SIM_BENCHMARK: czas ścienny, czas gotowości wszystkich sygnałów, udział świeżych próbek w punktach kontrolnych co około 1 s (po 10 s rozgrzewki), real_time_factor z różnicy /clock i czasu ściennego, średnie rdzenie CPU z cpu.stat, próbkowane maksimum i początkowa/końcowa pamięć cgroup v2. Pamięć obejmuje procesy i cache kontenera, nie jest RSS. Brak licznika oznacza null. Nie jest to pomiar bezstratności DDS ani dowód braku wycieku pamięci.
