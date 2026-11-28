# Gotowość do wydania 1.0.0-rc.1

Status: HOLD. To wersja źródłowa kandydata w PR, nie opublikowany release. Zakres zamrożony: cztery profile, trzy geometrie, scenariusze, panel lokalny, zapis rosbag2 i benchmark. Dalsze modele, MoveIt i renderowanie 3D w przeglądarce nie są warunkami wydania.

| Bramka | Stan |
| --- | --- |
| Testy funkcjonalne czterech profili i zapis | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46174255129), SHA bb8039cfbca8423415bf7f8e630fb69b664e1aeb |
| 90 s perception, 77 świeżych punktów na każdy sygnał, RTF 0.996, CPU 0.690 rdzenia, szczyt pamięci cgroup 612818944 B, gotowość 3.083 s | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46174442797/job/141069856974), SHA 71af0941cca3a1f5e7f465554387d7b3140bb8ce |
| Integralność eksportu i CI wersji kandydującej | NOT_RUN dla exact SHA kandydata do zakończenia CI |
| Archiwum źródłowe, wheel, wersje i sumy | test w CI kandydata; nie opublikowano artefaktu |
| Docker/Linux | PASS historyczny; Fedora/Podman i manualny panel NOT_RUN |
| Audyt CVE, prawa do dystrybucji | NOT_RUN; LICENSE UNDECIDED |
| Prywatny kontakt bezpieczeństwa | CONTACT_NOT_CONFIGURED |
| Niezależna recenzja R2 i zgoda merge | PENDING |
| Egzekwowanie ochrony main i pochodzenie artefaktu | GATE_UNENFORCED/PROVENANCE_UNVERIFIED do czasu potwierdzenia |
| Zgoda na publikację | PENDING |

## Odbiór lokalny

Na Linux, w katalogu dokładnej rewizji kandydata: `python3 scripts/sim_container.py doctor`, następnie `python3 scripts/sim_container.py gui`. W panelu wybierz percepcyjny, pomieszczenie, postój, 30 s i zapis eksperymentu. Sprawdź obrazy i skan, zakończenie, manifest z SHA-256, brakujące topiki i brak pozostawionych kontenerów. Powtórz z manipulatorem i scenariuszem ruchu ramienia. Następnie uruchom scenariusz awarii 35 s i sprawdź wygaszenie/przywrócenie podglądu oraz przycisk Zatrzymaj. Jeśli chcesz wspierać Podman/Fedora, powtórz na tym środowisku. Nie wymaga fizycznego robota.

## Przed publikacją

Niezależna recenzja, potwierdzona ochrona gałęzi, decyzja licencyjna i prywatny kanał bezpieczeństwa, skan CVE rzeczywistego obrazu, potwierdzenie praw do dystrybucji, osobna zgoda właściciela, zweryfikowany artefakt i atestacja pochodzenia. Nie zmieniamy config/release-gate.json bez dowodów. 1.0.0-rc.1 nie jest automatycznie gotowy do publikacji. Po odbiorze stabilna wersja 1.0.0 wymaga odrębnego exact-SHA CI.
