# Historia zmian

## 1.0.0-rc.1 (kandydat, nie wydano)

- 2026-11-28: zamrożenie zakresu, spójne metadane wersji, test archiwum źródłowego i wheel, inwentarz zależności oraz kryteria odbioru lokalnego.

- 2026-11-28: kontrola integralności eksportu SHA-256, liczby wiadomości i brakujących topiców, testy negatywne oraz rzeczywisty runbook.

- 2026-11-28: benchmark zasobów cgroup v2, dostępności sensorów i RTF, test 90 s profilu perception oraz deterministyczne testy liczników.

- 2026-11-28: stacjonarny manipulator 2R, regulacja pozycji w Gazebo, JointState, kinematyka prosta, scenariusz sweep, podgląd i test natywny.

- 2026-11-28: niezależne środowiska open/room/corridor, opcjonalny zapis rosbag2 z manifestem, miękkim limitem rozmiaru i eksportem z kontenera.

- 2026-11-28: podgląd sensorów w panelu lokalnym, odometria, IMU, zegar, skan LiDAR i miniatury RGB-D, wygaszanie nieaktualnych próbek, ograniczony protokół stdout.

- 2026-11-28: profil percepcyjny RGB-D, CameraInfo i statyczne TF LiDAR oraz kamery, oddzielny most optyczny i natywne testy geometrii.

- 2026-11-28: profile podstawowy i nawigacyjny, rzeczywisty sensor gpu_lidar Gazebo i przeszkody, automatyczna konfiguracja SDF, wybór w panelu i CLI, Mesa/EGL w obrazie, natywny test LaserScan.

- 2026-11-28: lokalny panel graficzny w przeglądarce, gotowe scenariusze, Start/Stop, diagnostyka, zwijane parametry, ograniczony log i kontrola dostępu HTTP.

- 2026-11-28: interaktywne menu launchera bez parametrów, gotowe scenariusze, walidacja przed pobieraniem, diagnostyka doctor, lista i czytelne informacje o uruchomieniu; zachowana automatyzacja CLI.

- 2026-11-28: scenariusze stationary/straight/arc/outage, zegar /clock, harmonogram awarii mostu i metryki 30-sekundowego testu. Integracja ROS Monitor i kontener poprzedniej rewizji PASS.

- 2026-11-28: samowystarczalny obraz ROS 2/Gazebo, launcher Docker/Podman, uruchamianie bez roota, CI tego samego obrazu i testy sprzątania.

- 2026-11-28: pierwszy model mobilny przeniesiony ze scenariusza ROS Monitor, supervisor Python, jednokierunkowy most ROS 2, pakiet, CLI i niezależny test Harmonic/Jazzy.

## [Unreleased]

- 2026-11-20: wydzielono źródła GitHub Pages w `pages/` zamiast `docs/`, wprowadzono allowlistę i wykrywanie instrukcji agentowych oraz notatek redakcyjnych. Usunięto `CONTRIBUTING.md` i powiązane odsyłacze.

- 2026-11-20: dodano strukturę architektury, Code of Conduct, governance i support, model zagrożeń, ADR bezpieczeństwa, runbook oraz politykę limitów znaków. Walidator dokumentacji z testami regresyjnymi jest częścią scaffold CI.

- 2026-11-20: ujednolicono kontrakt agentów APP z zasadami Research Autopilot, HomeServer i PRz: R0-R3, DoR/DoD, exact-SHA, granice uprawnień, bezpieczne merge/release, współpraca agentów i pięć lokalnych profili; dodano testy spójności dokumentacji.

- 2026-11-20 (E4.0 hardening): kontrolowane błędy dla boolowskiego JSON Schema i nieskalarnych SPDX; blokada ponownego inicjalizowania aplikacji wydanej; testy regresyjne oraz `pip check` w CI.

- 2026-11-20 (E4.0): inicjalizator metadanych app, syntetyczny przykład CLI i smoke test, mocniejsze kontrole SemVer, CFF, statusu release, SPDX i integralności raportów testowych. Pozostaje odrębna konfiguracja zasad ochrony gałęzi i rzeczywista atestacja wydania.

- Wersja początkowa szablonu. Nie jest to wydanie oprogramowania.

- 2026-11-19: dodano bezpieczny CI szablonu, walidację JSON Schema / RFC 3339 i YAML, testy negatywne, kontrolę podejrzanych plików oraz wzmocnioną bramkę wydania z SHA i sumami kontrolnymi. Wydanie aplikacji nadal pozostaje zablokowane do czasu rzeczywistych testów i zatwierdzenia.

### E4.0 — utwardzenie walidacji i weryfikacji PR #5

- Testy PR wykonują dokładne SHA gałęzi HEAD, a nie domyślny syntetyczny merge SHA.
- W CI budowana i kontrolowana jest wynikowa witryna MkDocs bez publikacji.
- Rozszerzono filtr poleceń agentowych i aktywnego HTML, walidację tytułu aplikacji oraz regresję negatywną.
- Ustawienia rulesetu `main` wymagają odrębnej administracyjnej zmiany; automatyczny PASS nie oznacza approval ani merge.
