# ROS Sim

Uniwersalne środowisko symulacyjne ROS 2 dla niezależnych aplikacji robotycznych i testów integracyjnych. Kandydat 1.0.0-rc.1 w rozwoju, bez opublikowanego wydania.

Pierwszy scenariusz: mobilny robot różnicowy, IMU, odometria, TF2. Model pochodzi z walidowanego scenariusza [ROS Monitor](https://github.com/MatPomGit/app-ros-monitor/pull/3); model jest teraz utrzymywany wyłącznie w ROS Sim. Nie wymaga fizycznego robota ani lib-ros.

## Uruchomienie w kontenerze (zalecane)

Wymagany jest działający Docker lub Podman oraz Python 3.11 lub nowszy do launchera. Zweryfikowany jest Docker na Linux; Podman/Fedora wymaga jeszcze odbioru. Przy pierwszym uruchomieniu aplikacja buduje lokalny obraz z ROS 2 Jazzy, Gazebo Harmonic, mostem i zależnościami; kolejne wykorzystują cache. Nie instaluje pakietów na hoście.

```bash
python run.py gui
```

Panel lokalny w przeglądarce: wybierz profil robota (podstawowy, nawigacyjny z LiDAR-em, percepcyjny z RGB-D lub manipulator 2R), środowisko, scenariusz, czas i Uruchom symulację. Opcjonalny zapis eksperymentu eksportuje pełne komunikaty ROS 2 do build/experiments. Dostępne są Zatrzymaj, Sprawdź środowisko, podgląd telemetrii, LiDAR i miniatur RGB-D, log techniczny i opcjonalne ustawienia zaawansowane. Nie wymaga instalacji GUI ani udostępniania portów kontenera. Zakończ panel przyciskiem lub Ctrl+C; zamknięcie karty nie zatrzymuje symulacji.

Menu terminalowe: `python run.py`. Wybierz numer scenariusza, zaakceptuj czas (domyślnie 120 s) i uruchom. Domena 87, izolowana sieć i sprzątanie są automatyczne. Ctrl+C kończy symulację. `python run.py doctor` sprawdza silnik i dostępność obrazu bez uruchamiania. `python run.py list` pokazuje scenariusze bez wymagania Docker/Podman.

Automatyzacja bez pytań:

```bash
python run.py run --duration 120 --scenario arc
```

Można jawnie wybrać `--engine docker` lub `--engine podman` przed `run`. Kontener działa bez GUI, w odrębnej sieci wewnętrznej bez portów hosta. Scenariusze: stationary, straight, arc, outage. Przykład awarii: `python run.py run --duration 35 --scenario outage --outage-seconds 5`. Zegar `/clock` umożliwia użycie czasu symulacji. Zewnętrzni konsumenci wymagają jawnej konfiguracji wspólnego izolowanego środowiska; sam host nie zobaczy topiców kontenera.

Test wydajności bez dodatkowych pakietów: `python run.py run --profile perception --duration 120 --benchmark`. Raportuje RTF, dostępność sensorów i zasoby kontenera.

## Uruchomienie natywne (opcjonalne)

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

[Status kandydata](docs/release-readiness.md) | [Odzyskiwanie i diagnostyka](docs/operations/runbook.md) | [Kontrakty](docs/contracts.md) | [Architektura](ARCHITECTURE.md) | [Testy](docs/testing.md) | [Plan](docs/roadmap.md).

## Licencja

Kod własny: [Apache-2.0](LICENSE). ROS 2, Gazebo, modele i zależności obrazu zachowują własne licencje. Dystrybucja kompletnego obrazu wymaga osobnego audytu.

Launcher tworzy `.venv` dla lokalnego panelu i CLI; aplikacja nie ma zależności Python runtime. ROS 2/Gazebo pobierane są przez istniejący mechanizm budowy obrazu. Docker lub Podman pozostają wymaganiami systemowymi.


Linux: uruchom `run.sh` dwuklikiem (jeśli menedżer plików wykonuje skrypty) albo `./run.sh` w terminalu. Skrypt jest wykonywalny i domyślnie otwiera GUI; argumenty CLI są przekazywane do `run.py`. Jeśli menedżer otwiera tekst, wybierz Uruchom lub uruchom w terminalu.
