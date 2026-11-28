# Testy i dowody

**Walidacja szkieletu:** zainstaluj zależności w izolowanym środowisku i uruchom:

```bash
python -m pip install -r requirements-ci.txt
python scripts/validate_repository.py --phase scaffold
python scripts/validate_documentation.py
python -m pip check
python -m unittest discover -s tests -v
python src/example_cli.py --output outputs/example.synthetic.json
```

Walidator dokumentacji wymusza liczbę znaków Unicode zgodnie z [polityką](../config/documentation-policy.json); przekroczenie limitu, zły format polityki lub brak wymaganej dokumentacji powodują FAIL. Sama długość i obecność dokumentów nie potwierdzają kompletności architektury, weryfikacji zagrożeń ani prawdziwości deklaracji.

Walidator sprawdza JSON Schema Draft 2020-12, format `date-time` przykładowego zdarzenia syntetycznego, zgodność metadanych, autorstwo oraz wybrane sygnatury sekretów i ryzykowne ścieżki. Skaner nie zastępuje audytu prywatności ani badania rzeczywistych danych. Walidacja strukturalna jest niezależna od testów sprzętowych.

**Hierarchy dowodów:** test strukturalny, jednostkowy, kontraktowy, integracyjny, instalacyjny, kompatybilności oraz walidacja fizycznego urządzenia (gdy dotyczy). Test na emulatorze nie jest dowodem walidacji fizycznej. Dla każdego raportu zapisz exact SHA, runtime, środowisko, wersje, parametry, wynik i ograniczenia. `NOT_RUN` nie znaczy `PASS`.

Testy wykonuj w izolowanym środowisku, z minimalnymi uprawnieniami i bez ujawniania sekretów. Wydanie jest odrębną czynnością, patrz [Wydania](releases.md).


## Kontrola publicznej witryny

CI buduje stronę statyczną bez publikacji: `python -m mkdocs build --strict` oraz `python scripts/validate_pages.py --site-dir site`. Sprawdza zgodność kodu z bieżącym SHA `pull_request.head.sha` (lub SHA zdarzenia push); poprawny test PR nie jest testem konfiguracji GitHub Pages ani zgodą na publikację.

## Testy symulatora

`python -m unittest discover -s tests -p test_sim.py -v` sprawdza model, kontrakt, walidację, izolację poleceń i restart mostu. Workflow ROS 2 simulation buduje wheel, sprawdza entrypoint i uruchamia native_sim.py w kontenerze z wewnętrzną siecią. Kryterium: rzeczywiste topic IMU/odom/TF, ruch >0.05 m, co najmniej 30 wiadomości odometrii, restart mostu. Dowód historyczny modelu: [Monitor CI](https://github.com/MatPomGit/app-ros-monitor/actions/runs/46160863248/job/141027639708), SHA 75370332fbad691aa3c6b783bbca454ac1619883. Pierwsza implementacja app-ros-sim (SHA 293c794fc70150198146d32b938c155e676df38a) uzyskała [PASS](https://github.com/MatPomGit/app-ros-sim/actions/runs/46163528853/job/141035914914). Test nie jest walidacją sprzętu ani GUI.

Nowy workflow buduje kanoniczny Dockerfile przez launcher i testuje rzeczywistą symulację w tym samym obrazie bez roota. Unit testy sprawdzają wybór silnika, izolację i sprzątanie zasobów. Bieżące CI wymaga potwierdzenia; Podman i GUI kontenerowe NOT_RUN.

Poprzedni kontener i integracja konsumenta: [ROS Sim PASS](https://github.com/MatPomGit/app-ros-sim/actions/runs/46164014506), SHA 1fe49abfb70288b9df21ece37d4cc13035165b5b; [ROS Monitor PASS](https://github.com/MatPomGit/app-ros-monitor/actions/runs/46164075391), SHA 690f89df6d49e4452bb3e4ca806ec69218fe2820. Oba PR scalone. Nowe testy: scenariusz awarii w launcherze, 30 s ruchu po łuku z odczytem /clock, metryki callbacków i RSS procesu testowego, testy jednostkowe harmonogramu na zegarze deterministycznym. Wynik nowej rewizji wymaga CI; nie jest to długotrwały test obciążeniowy ani pomiar zużycia zasobów całego kontenera.

Scenariusze i /clock: [PASS](https://github.com/MatPomGit/app-ros-sim/actions/runs/46166915215) dla SHA 116e752be09d689d10715665b67f177f600ba22f. Nowe testy menu sprawdzają wartości domyślne, błędy wejścia, walidację czasu awarii przed build, anulowanie, listę bez silnika i odczytowy doctor. Wyniki nowego SHA wymagają CI. Menu nie wymaga dodatkowych zależności na hoście.

Menu i doctor: [PASS](https://github.com/MatPomGit/app-ros-sim/actions/runs/46167545919), SHA 6081020dca5c7b5b6982d6df349956fc351ae655. Testy panelu: python -m unittest discover -s tests -p test_panel.py -v. Sprawdzają prawdziwe lokalne HTTP, Host/Origin/token, walidację, pojedynczą operację, zatrzymanie, odmowę wyjścia podczas pracy i odczyt logu rzeczywistego procesu Python. Nowy SHA wymaga CI; manualny test przeglądarki i pełnego cyklu GUI z silnikiem NOT_RUN.

Profil nawigacyjny: test XML/kontraktu, walidacja parametrów launchera i panelu, native_lidar.py w izolowanym kontenerze bez GPU. Kryterium: co najmniej trzy rzeczywiste LaserScan, 181 próbek, poprawne kąty i zakres, przednia ściana w 1.4–2.1 m. Bazowy native_sim pozostaje niezależny. Wynik nowej rewizji NOT_RUN do zakończenia CI. Dokumentacja Gazebo: https://gazebosim.org/docs/harmonic/sensors/.

Profil navigation i testy panelu: [PASS](https://github.com/MatPomGit/app-ros-sim/actions/runs/46169003685/job/141052905748), SHA 8c9e04fb914ea15c35feb04d71a4fc6e5b5cfde0; rzeczywisty pomiar front_wall=1.720 m, 181 wiązek, frame monitor_robot/base_link/navigation_lidar. Nowy test sprawdza jego statyczny TF, a native_rgbd.py obraz RGB i 32FC1, wymiary, CameraInfo, ramkę optyczną, głębię ściany i TF. Bieżące CI NOT_RUN do zakończenia. To nie jest test ręcznej obsługi panelu.

Podgląd: test_preview.py sprawdza wygasanie, konwersję BGR/32FC1 i endian, walidację limitów, rzeczywisty proces potomny i rozdzielenie logów. Native RGB-D sprawdza także dane odczytane przez Preview w osobnym kontekście ROS; launcher outage uruchamia --preview. Aktualne wyniki wymagają CI. Manualny odbiór przeglądarkowy pozostaje NOT_RUN.

Nowe testy: niezależny wybór geometrii i sensorów, walidacja zapisu w panelu, natywny eksperyment 15 s z eksportem SQLite i manifestu przez launcher. CI sprawdza niepustą bazę i obecność topicu odometrii; nie potwierdza kompletności wszystkich sensorów, limitu rozmiaru w rzeczywistym obciążeniu ani Podmana. Nowa rewizja NOT_RUN do zakończenia CI.

Manipulator: testy strukturalne SDF, kinematyki prostej i odrzucania niezgodnych scenariuszy; native_arm.py sprawdza realny JointState i osiągnięcie zadanych kątów 0.6/-0.5 rad z tolerancją 0.1 rad, oraz odczyt podglądu. CI NOT_RUN dla nowej rewizji; nie jest to niezależna weryfikacja pozycji końcówki ani walidacja dynamiki fizycznej.

Podgląd: [PASS](https://github.com/MatPomGit/app-ros-sim/actions/runs/46173541883), SHA c242d11630b24a43dc73afe9c86fa0a5c766e744. Nowy test 90 s perception sprawdza rzeczywiste sygnały, brak cofania zegara, dodatni RTF, >=30 punktów po rozgrzewce i >=90% świeżych punktów na sygnał. Próg jest kryterium testu stabilności, nie deklarowanym SLA. CPU/pamięć są raportowane, bez arbitralnych progów sprzętowych. Testy deterministyczne sprawdzają liczniki, brak cgroup i cofanie zegara. Nowe CI NOT_RUN do zakończenia. Próby wielogodzinne, Podman i manualny panel pozostają otwarte.

Stabilizacja: [PASS rejestracja i środowiska](https://github.com/MatPomGit/app-ros-sim/actions/runs/46173964986), SHA 2c44e632b3882b8202b661215dab39fd352bb8bf; [PASS manipulator](https://github.com/MatPomGit/app-ros-sim/actions/runs/46174255129), SHA bb8039cfbca8423415bf7f8e630fb69b664e1aeb. Nowa kontrola eksportu: testy negatywne uszkodzenia, dodatkowego/brakującego pliku, symlinków i ścieżek; CI weryfikuje rzeczywisty bag, SHA-256 i obecność wiadomości wszystkich topiców podstawowego profilu. Wynik nowej rewizji wymaga CI.

Kandydat 1.0.0-rc.1: [historyczny benchmark PASS](https://github.com/MatPomGit/app-ros-sim/actions/runs/46174442797/job/141069856974) w SHA 71af0941cca3a1f5e7f465554387d7b3140bb8ce. RTF 0.99617, 0.69007 rdzenia CPU, szczyt cgroup 612818944 B, gotowość 3.08296 s, 77 punktów i 100% świeżych danych każdego sygnału, zero cofnięć zegara. Nowe CI sprawdza wheel znormalizowanej wersji PEP 440, archiwum git z exact SHA, listę scenariuszy po rozpakowaniu, obecność plików panelu i SDF, zgodność metadanych oraz inwentarz rzeczywistego obrazu. Sumy w logu nie są atestacją i archiwum nie jest publikowane.
