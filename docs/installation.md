# Instalacja

## Kontener (domyślny)

Wymagania hosta: działający Docker lub Podman, Python 3, dostęp do sieci przy pierwszym budowaniu i przestrzeń dyskowa na obraz. Nie są wymagane ROS 2, Gazebo ani pakiety Pythona aplikacji na hoście. Nie instalujemy silnika kontenerowego, nie używamy sudo i nie zmieniamy konfiguracji hosta.

```bash
python3 scripts/sim_container.py build
python3 scripts/sim_container.py run --duration 120 --motion
```

Run buduje obraz z lokalnego źródła, wykorzystując cache, i uruchamia nieuprzywilejowany kontener z prywatną siecią wewnętrzną. Po zakończeniu usuwa własny kontener i sieć; obraz pozostaje w cache. Podman jest wybierany jako pierwszy, jeżeli dostępny; wymuś --engine docker, aby użyć Docker. CI weryfikuje Docker; Podman/Fedora pozostają do odbioru. Obraz nie jest publikowany. Pierwsze budowanie pobiera bazę i APT; kolejne może wykorzystać lokalny cache, nie jest gwarantowany pełny tryb offline po jego usunięciu.

Tryb kontenerowy jest headless. Nie udostępnia DDS hostowi ani innym sieciom. Konsumenci muszą działać w tym samym autoryzowanym, izolowanym środowisku; dalsza integracja jest osobnym testem.

## Natywnie (opcjonalnie)

Ubuntu 24.04, ROS 2 Jazzy i Gazebo Harmonic, Python zgodny z ABI ROS. Wymagane ros-jazzy-ros-gz-sim, ros-jazzy-ros-gz-bridge, ros-jazzy-tf2-ros-py.

```bash
source /opt/ros/jazzy/setup.bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install --no-deps .
ros-sim describe
ros-sim run --domain 87 --duration 60
```

Headless domyślnie. Opcja --gui wymaga systemu graficznego; niezweryfikowana w CI. Nie uruchamiaj w domenie rzeczywistych urządzeń. Tryb motion wymaga izolowanego środowiska; marker ROS_SIM_ISOLATED nie zastępuje izolacji. Brak publicznego instalatora lub wydania.
