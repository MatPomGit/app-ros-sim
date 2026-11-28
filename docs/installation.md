# Instalacja

## Kontener (domyślny)

Wymagania hosta: działający Docker lub Podman, Python 3, dostęp do sieci przy pierwszym budowaniu i przestrzeń dyskowa na obraz. Nie są wymagane ROS 2, Gazebo ani pakiety Pythona aplikacji na hoście. Nie instalujemy silnika kontenerowego, nie używamy sudo i nie zmieniamy konfiguracji hosta.

```bash
python3 scripts/sim_container.py gui
```

Panel otwiera domyślną przeglądarkę na losowym porcie 127.0.0.1, bez instalowania pakietów GUI. Opcja gui --no-browser wypisuje adres bez otwierania przeglądarki. Ustawienia zaawansowane są zwinięte. Uruchom/Zatrzymaj i Sprawdź środowisko wywołują dotychczasowy launcher; panel nie renderuje świata Gazebo. Zakończenie panelu wymaga zatrzymania aktywnej operacji. Zamknięcie karty nie kończy procesu. Ctrl+C zatrzymuje owned launcher i czeka na jego sprzątanie.

Menu terminalowe: `python3 scripts/sim_container.py`.

Menu wyświetla cztery scenariusze z opisem, domyślny czas 120 s i potwierdzenie. Niepoprawny czas jest odrzucany przed budowaniem. Rezygnacja nie tworzy obrazu ani sieci. `doctor` sprawdza dostęp do silnika i lokalny obraz bez zmian. `list` działa bez silnika. W terminalu nieinteraktywnym użyj jawnego `run`, np. `python3 scripts/sim_container.py run --scenario straight`. `build` przygotowuje sam obraz.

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

Scenariusze kontenerowe: --scenario stationary/straight/arc/outage. Aby odczytać graf podczas pracy, w drugim terminalu użyj `docker exec NAZWA_KONTENERA bash -c 'source /opt/ros/jazzy/setup.bash && ros2 topic list'` (lub podman exec). Nazwa jest wypisana przez launcher. Nie udostępniaj portów DDS hostowi. Konsument w tym samym kontenerze lub jawnie współdzielący jego namespace sieciowy musi użyć właściwej domeny i LOCALHOST; taki wariant dla dowolnych aplikacji wymaga jeszcze osobnych testów.

W panelu wybierz profil Podstawowy (IMU, odometria, TF2) albo Nawigacyjny (dodatkowy LiDAR i przeszkody). CLI: `python3 scripts/sim_container.py run --profile navigation --duration 60`; menu terminalowe: `python3 scripts/sim_container.py menu --profile navigation`. Mesa/EGL są instalowane w obrazie, nie na hoście. Gazebo Harmonic używa renderowania programowego dla headless LiDAR; może być wolniejsze, wynik CI pozostaje do weryfikacji. Nie wymaga ręcznej edycji SDF.

Profil percepcyjny (perception) dodaje RGB-D 320 × 240, nominalnie 5 Hz oraz statyczne TF sensorów. Wybierz z listy panelu albo `python3 scripts/sim_container.py run --profile perception --duration 60`. Nie instaluje dodatkowych pakietów na hoście. Wynik natywnego RGB-D wymaga CI; obraz nie jest jeszcze wyświetlany w panelu.

Panel automatycznie włącza odczytowy podgląd sensorów. LiDAR i obrazy pojawiają się w odpowiednim profilu; miniatury i telemetria aktualizują się około raz na sekundę, a brak świeżego pomiaru czyści podgląd. Nie są to dane do analizy ilościowej w pełnej rozdzielczości. CLI może włączyć strumień --preview w kontenerze.

Środowisko wybierz niezależnie od profilu: automatyczne, otwarte, pomieszczenie, korytarz. Opcja Zapisz eksperyment zapisuje pełne komunikaty w rosbag2, nie miniatury. CLI: `python3 scripts/sim_container.py run --profile navigation --environment corridor --duration 60 --record`. Zapis trafia do ignorowanego przez Git build/experiments/<id>. Odczytaj manifest.json; status incomplete nie jest poprawnym eksperymentem. Limit 300 s/512 MiB (miękki). Po błędzie kopii sprawdź nazwę zachowanego kontenera w logu i odzyskaj dane poleceniem docker/podman cp; usuń kontener dopiero po weryfikacji kopii. Zapis wymaga wolnego dysku. Bez opcji record nie zapisujemy bag.

Manipulator wybierz jako profil arm. Panel ukrywa jazdę prosto i po łuku, udostępnia ruch ramienia oraz podgląd kątów i obliczonej końcówki. CLI: `python3 scripts/sim_container.py run --profile arm --scenario sweep --duration 60 --preview`. Zapis eksperymentu może objąć JointState i zegar. To edukacyjny model 2R, nie sterownik fizycznego manipulatora.

Benchmark: `python3 scripts/sim_container.py run --profile perception --duration 120 --benchmark`. Raport JSON ROS_SIM_BENCHMARK pojawia się po zakończeniu. Można zachować stdout do pliku w build/. W trybie awarii niższa dostępność jest spodziewana; porównuj tylko identyczny profil, środowisko, scenariusz i host. Standardowy panel nie wymaga konfiguracji benchmarku.

Po eksporcie sprawdź status, message_counts i missing_topics w manifest.json. Launcher automatycznie porównuje rozmiary i SHA-256 plików bag przed usunięciem kontenera. Procedura odzyskiwania: [runbook](operations/runbook.md).

Kandydat 1.0.0-rc.1: wspierany zakres podlegający odbiorowi to Linux, Python >=3.11, Docker z dostępem do silnika. Podman jest zaimplementowany, ale niezweryfikowany na Fedorze. Przed pierwszym stabilnym wydaniem wykonaj procedurę z [listy odbioru](release-readiness.md). Instalacja nie wymaga fizycznego robota.
