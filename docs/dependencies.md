# Zależności

Kontener dostarcza ROS 2 Jazzy, Gazebo Harmonic, ros_gz_bridge, tf2_ros, Python i zainstalowany pakiet ROS Sim. Dockerfile jest kanoniczną receptą środowiska. Baza przypięta digestem, APT niezamrożone; lista zainstalowanych wersji jest w /opt/ros-sim/apt-packages.tsv. Brak zależności runtime z PyPI. Setuptools i wheel z APT służą do budowania lokalnego pakietu. Na hoście wymagany Docker lub Podman i Python 3; alternatywnie ręcznie skonfigurowane środowisko natywne. Licencje i prawo do dystrybucji obrazu pozostają do audytu.

Runtime obejmuje także rosbag2 i SQLite oraz Mesa/EGL. Python: brak dodatkowych zależności PyPI w runtime; build setuptools. Lista APT z rzeczywistego obrazu jest dostępna lokalnie: `docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges ros-sim:local cat /opt/ros-sim/apt-packages.tsv`. To inwentarz, nie SBOM ani wynik skanu CVE. Skan podatności i przegląd licencji wszystkich zależności: NOT_RUN. Nie deklarujemy reprodukowalności APT bez zamrożenia pakietów.

CI kandydata wypisuje ID zbudowanego obrazu, pełny inwentarz APT i jego SHA-256. Nie zastępuje skanu CVE ani audytu licencji. Nie uruchamiamy nieprzypiętego skanera ani płatnej usługi; faktyczny skan pozostaje bramką publikacji.

Kod własny app-ros-sim podlega Apache-2.0; nie jest to licencja całego obrazu kontenera ani jego zewnętrznych komponentów. Audyt redystrybucji pozostaje otwarty.
