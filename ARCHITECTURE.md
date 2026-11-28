# Architektura ROS Sim

```text
ros-sim CLI / Python Supervisor
  | Gazebo Harmonic (model SDF, fizyka)
  | Gazebo Transport (syntetyczne sensory)
  | ros_gz_bridge (tylko GZ -> ROS)
  v
ROS 2 Jazzy / DDS -> niezależne aplikacje
```

ROS Sim posiada modele, uruchamianie i cykl życia procesów. Nie zawiera kodu lib-ros, ROS Monitor ani aplikacji sterujących. Konsumenci korzystają ze standardowych komunikatów i wersjonowanej konfiguracji. Jednokierunkowy most nie przyjmuje cmd_vel z ROS. Supervisor ogranicza czas symulacji, zamyka własne grupy procesów i umożliwia kontrolowany restart mostu. Tryb GUI oznacza okno Gazebo, nie własny panel. CI headless używa wewnętrznej sieci kontenera; w użyciu lokalnym domena DDS i LOCALHOST nie są granicą bezpieczeństwa.

[Komponenty](docs/architecture/components.md) | [Przepływ danych](docs/architecture/data-flow.md) | [Zagrożenia](docs/security/threat-model.md).

Dockerfile dostarcza kompletny runtime w obrazie lokalnym. scripts/sim_container.py buduje go na żądanie i zarządza wyłącznie własną siecią/kontenerem. Uruchomienie headless w izolacji jest domyślne; natywny tryb pozostaje osobną opcją.
