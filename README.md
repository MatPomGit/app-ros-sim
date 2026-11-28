# ROS Sim

Uniwersalne środowisko symulacyjne ROS 2 dla niezależnych aplikacji robotycznych i testów integracyjnych. Wersja 0.1.0 w rozwoju, bez wydania.

Pierwszy scenariusz: mobilny robot różnicowy, IMU, odometria, TF2. Model pochodzi z walidowanego scenariusza [ROS Monitor](https://github.com/MatPomGit/app-ros-monitor/pull/3); osobna aplikacja przejmuje jego utrzymanie po potwierdzeniu migracji. Nie wymaga fizycznego robota ani lib-ros.

## Uruchomienie

Na Ubuntu 24.04 z ROS 2 Jazzy i Gazebo Harmonic:

```bash
source /opt/ros/jazzy/setup.bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install --no-deps .
ros-sim describe
ros-sim run --domain 87 --duration 120
```

Szczegóły w [instalacji](docs/installation.md). Dodaj `--gui` dla okna Gazebo. Konsument uruchomiony na tym samym hoście musi użyć domeny 87. Tryb ruchu `--motion` dostępny wyłącznie w jawnie izolowanym środowisku testowym; nie łączy się z rzeczywistym robotem.

[Kontrakty](docs/contracts.md) | [Architektura](ARCHITECTURE.md) | [Testy](docs/testing.md) | [Plan](docs/roadmap.md).
