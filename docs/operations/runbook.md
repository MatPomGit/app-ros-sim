# Instrukcja operacyjna ROS Sim

Aplikacja lokalna, nie usługa systemowa. Wymaga Pythona 3 i działającego Docker/Podman. Weryfikacja historyczna: Docker na GitHub-hosted Ubuntu; Podman/Fedora i manualny panel pozostają NOT_RUN.

## Uruchomienie i diagnostyka

```bash
python3 scripts/sim_container.py doctor
python3 scripts/sim_container.py gui
```

Wybierz profil, środowisko i scenariusz, opcjonalnie zapis eksperymentu. Panel słucha na losowym porcie 127.0.0.1. Nie udostępniaj portu na zewnątrz. Pierwsze budowanie pobiera pakiety, następne korzystają z cache. Jeśli silnik jest niedostępny, sprawdź jego stan i uprawnienia; aplikacja nie uruchamia sudo. Jeśli podgląd jest pusty, sprawdź log, profil i czas świeżości sygnałów. Przy awarii mostu brak danych jest oczekiwany.

## Zatrzymanie i odzyskanie

Użyj Zatrzymaj lub Ctrl+C, następnie poczekaj na zakończenie sprzątania. Zamknięcie karty nie kończy procesu. Jeśli operacja została przerwana siłowo, sprawdź tylko kontener i sieć o identyfikatorze wypisanym przez launcher:

```bash
docker ps -a --filter name=ros-sim-
docker network ls --filter name=ros-sim-
```

Nie wykonuj globalnego prune. W przypadku nieudanego eksportu zachowaj kontener. Skopiuj jego katalog /home/simuser/experiment do nowego prywatnego katalogu, sprawdź pliki i manifest. Weryfikacja lokalna z repozytorium (Python >=3.11):

```bash
PYTHONPATH=src python3 -c 'from ros_sim.integrity import verify_export; import sys; print(verify_export(sys.argv[1]))' build/experiments/IDENTYFIKATOR
```

Usuń wyłącznie swój zatrzymany kontener i jego sieć dopiero po potwierdzeniu kopii. Nie kasuj eksperymentów automatycznie. Manifest z brakującymi topicami oznacza ograniczony materiał badawczy nawet gdy integralność jest poprawna.

## Aktualizacja i powrót

Zatrzymaj aktywne sesje; zachowaj build/experiments poza repozytorium, jeżeli aktualizujesz lub przenosisz katalog. Używaj zweryfikowanego SHA i ponownie uruchom doctor. Powrót: wybierz poprzedni zweryfikowany commit w osobnym katalogu, zbuduj obraz i powtórz test instalacyjny. APT nie jest w pełni zamrożone, więc ponowne zbudowanie nie gwarantuje identycznego digestu. Brak publicznego instalatora, wydania i gwarancji kompatybilności fizycznych robotów.

[Instalacja](../installation.md) | [Bezpieczeństwo](../../SECURITY.md) | [Wydania](../releases.md)

Start: `python run.py gui` (panel), `python run.py doctor` (diagnostyka). Launcher tworzy lokalne `.venv`; istniejący kontener instaluje ROS 2/Gazebo bez zmiany hosta.


Linux: uruchom `run.sh` dwuklikiem (jeśli menedżer plików wykonuje skrypty) albo `./run.sh` w terminalu. Skrypt jest wykonywalny i domyślnie otwiera GUI; argumenty CLI są przekazywane do `run.py`. Jeśli menedżer otwiera tekst, wybierz Uruchom lub uruchom w terminalu.
