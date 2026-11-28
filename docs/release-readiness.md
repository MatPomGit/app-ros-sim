# Gotowość do wydania

Decyzja: HOLD. Zakres funkcjonalny pierwszego wydania zamrożony: cztery profile, trzy geometrie, scenariusze, lokalny panel, zapis eksperymentów i benchmark. Przyszłe funkcje poza zakresem. Bieżące metadane 0.1.0 development, nie tag ani wydanie.

| Bramka | Stan |
| --- | --- |
| Testy funkcjonalne Docker, odometrii, LiDAR, RGB-D, zapisu, manipulatora | PASS historyczny, SHA bb8039cfbca8423415bf7f8e630fb69b664e1aeb, run 46174255129 |
| CI najnowszego SHA, soak i integralność eksportu | NOT_RUN do zakończenia |
| Ręczny pełny cykl panelu i Podman/Fedora | NOT_RUN |
| Audyt CVE oraz licencji aplikacji i obrazu | NOT_RUN; LICENSE UNDECIDED |
| Prywatny kanał bezpieczeństwa | CONTACT_NOT_CONFIGURED |
| Niezależna recenzja R2 i zgoda merge | PENDING |
| Finalny artefakt i atestacja pochodzenia | PROVENANCE_UNVERIFIED |
| Decyzja o wersji, dystrybucji i publikacji | PENDING |

Nie zmieniamy config/release-gate.json bez dowodów. Po zielonym CI: recenzja, odbiór lokalny, audyt zależności/licencji, wybór wersji kandydata i osobny przebieg na finalnym SHA. Fizyczny robot nie jest wymagany dla symulatora. Obsługa Podmana nie jest obietnicą zgodności z każdą Fedorą.
