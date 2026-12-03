# Plan rozwoju ROS Sim

Wersja planu: 1.1.0, 3 grudnia 2026 r.

## Stan i granice

| Etap | Zakres | Stan |
| --- | --- | --- |
| 0.1.0 | Model różnicowy, IMU, odometria, TF2, CLI i restart mostu | Zaimplementowano; dowody historyczne |
| 0.2.0 | Integracja ROS Monitor, scenariusze i awarie, zegar, menu, panel oraz LiDAR | Dowody historyczne dla wskazanych rewizji |
| 0.3.0 | RGB-D, statyczne TF, podgląd, niezależne środowiska, rosbag2, manipulator 2R i benchmark | Zakres obecnego kandydata; dowody rozdzielone w [testach](testing.md) |
| 1.0.0-rc.1 | Cztery profile, trzy geometrie, panel i eksport, bez rozbudowy zakresu | Kandydat; [bramki odbioru](release-readiness.md) |
| 1.0.0 | Stabilny kontrakt po odbiorze | HOLD: audyt, pochodzenie artefaktu i decyzja wydawnicza |

ROS Sim jest źródłem syntetycznych scenariuszy, modeli i telemetrii w ROS 2 Jazzy i Gazebo Harmonic. Nie zależy od lib-ros. [ROS Monitor](https://github.com/MatPomGit/app-ros-monitor) używa przypiętej rewizji symulatora w testach, a [ARC-Robo](https://github.com/MatPomGit/arc-robo/blob/main/.gitmodules) utrzymuje własny zestaw pinów. [Robo Perception](https://github.com/MatPomGit/app-robo-perception) obecnie czyta pliki lokalne; nie ma potwierdzonego przepływu ROS Sim → Robo Perception. Syntetyczne RGB-D nie zastępuje walidacji LWIR ani dowodu zgodności dynamiki fizycznej.

## Priorytety i kryteria odbioru

| Priorytet | Zadanie | Kryterium odbioru |
| --- | --- | --- |
| P0 | Domknąć odbiór 1.0.0-rc.1 bez nowych profili. | Zapisać SHA, wersje, środowisko i wynik testów pakietu wheel, archiwum, profili, restartu mostu i integralności eksportu. W przejściu manualnym sprawdzić panel, zatrzymanie i sprzątanie izolowanych zasobów. |
| P0 | Rozdzielić deklaracje zgodności. | Rozróżnić dowody Docker/Linux, Fedora/Podman i manualnego panelu. Jeśli Podman nie zostanie odebrany, pozostawić go poza deklarowanym zakresem. Wynik headless nie zastępuje odbioru interfejsu. |
| P1 | Zachować odtwarzalny scenariusz dla ARC-Robo i ROS Monitor. | Zapisać piny obu APP, konfigurację profilu, inwentarz pakietów, topiki, typy, ramki, podstawę czasu i wyniki utraty/odzyskania strumienia. Nie wymuszać aktualizacji pinu w badaniu. |
| P1 | Przygotować decyzję o 1.0.0. | Wykazać prawa do dystrybucji zależności, audyt obrazu, prywatny kontakt bezpieczeństwa, niezależną recenzję, pochodzenie artefaktu i osobną zgodę na publikację. |
| P2 | Rozważyć import przykładu RGB-D przez Robo Perception. | Zacząć od jednej syntetycznej próbki i jawnie uzgodnionego mapowania jednostek i czasu, tylko jeśli potwierdzony odbiorca potrzebuje integracji. Nie dodawać kolejnego środowiska ani mostu do fizycznego robota. |

Źródła: [kontrakty](contracts.md), [zależności](dependencies.md) i [testy](testing.md).
