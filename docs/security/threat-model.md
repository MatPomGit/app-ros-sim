# Model zagrożeń

Syntetyczne dane mogą kolidować z rzeczywistymi topicami w tej samej domenie DDS. Używamy dedykowanej domeny, LOCALHOST, jawnej partycji i w CI wewnętrznej sieci Docker bez routingu zewnętrznego, bez sekretów i uprawnień dodatkowych. Marker izolacji nie zastępuje sieciowej izolacji. Most jest jednokierunkowy, brak komend ROS do symulatora; ruch syntetyczny tylko z Gazebo Transport. Supervisor zarządza własnymi grupami procesów; timeout ogranicza pracę, ale nie gwarantuje odzyskania po SIGKILL całego hosta. Zależności i licencje wymagają audytu, brak deklaracji pełnego bezpieczeństwa.

Launcher buduje obraz lokalnie i uruchamia go jako UID 10001, bez dodatkowych capabilities, bez publikacji portów, bez montowania katalogów hosta i bez socketu kontenerowego. Nie instaluje oprogramowania na hoście ani nie używa sudo. Podczas build wymagany jest dostęp do repozytoriów pakietów. APT nie jest w pełni przypięte, obraz nie jest publikowany. Tryb natywny pozostaje jawny.
