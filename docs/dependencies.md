# Zależności

Kontener dostarcza ROS 2 Jazzy, Gazebo Harmonic, ros_gz_bridge, tf2_ros, Python i zainstalowany pakiet ROS Sim. Dockerfile jest kanoniczną receptą środowiska. Baza przypięta digestem, APT niezamrożone; lista zainstalowanych wersji jest w /opt/ros-sim/apt-packages.tsv. Brak zależności runtime z PyPI. Setuptools i wheel z APT służą do budowania lokalnego pakietu. Na hoście wymagany Docker lub Podman i Python 3; alternatywnie ręcznie skonfigurowane środowisko natywne. Licencje i prawo do dystrybucji obrazu pozostają do audytu.
