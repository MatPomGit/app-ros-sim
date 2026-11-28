# Macierz zgodności

| Środowisko | Stan |
| --- | --- |
| Ubuntu 24.04 / Jazzy / Harmonic headless | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46163528853), SHA 293c794fc70150198146d32b938c155e676df38a |
| Dockerfile i launcher | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46164014506), SHA 1fe49abfb70288b9df21ece37d4cc13035165b5b |
| Integracja ROS Monitor | [PASS historyczny](https://github.com/MatPomGit/app-ros-monitor/actions/runs/46164075391), SHA 690f89df6d49e4452bb3e4ca806ec69218fe2820 |
| Zegar i scenariusze awarii | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46166915215), SHA 116e752be09d689d10715665b67f177f600ba22f |
| Interaktywne menu i diagnostyka launchera | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46167545919), SHA 6081020dca5c7b5b6982d6df349956fc351ae655 |
| Lokalny panel, testy HTTP | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46169003686), SHA 8c9e04fb914ea15c35feb04d71a4fc6e5b5cfde0; manualny GUI NOT_RUN |
| LiDAR / Mesa EGL, profil nawigacyjny | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46169003685), ten sam SHA |
| Statyczne TF i profil percepcyjny RGB-D | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46173167982), SHA a1ae17b65fc9b2bc7ec11d97f5368c026d1aa5ac |
| Środowiska i rejestracja rosbag2 | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46173964986), SHA 2c44e632b3882b8202b661215dab39fd352bb8bf |
| Manipulator 2R i JointState | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46174255129), SHA bb8039cfbca8423415bf7f8e630fb69b664e1aeb |
| Integralność eksportu i pokrycie topiców | NOT_RUN dla nowej rewizji |
| Podgląd sensorów | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46173541883), SHA c242d11630b24a43dc73afe9c86fa0a5c766e744 |
| Benchmark 90 s, perception | [PASS historyczny](https://github.com/MatPomGit/app-ros-sim/actions/runs/46174442797/job/141069856974), SHA 71af0941cca3a1f5e7f465554387d7b3140bb8ce |
| Kandydat 1.0.0-rc.1 | NOT_RUN do zakończenia CI jego dokładnego SHA |
| Podman / Fedora | NOT_RUN |
| Gazebo GUI | NOT_RUN |
| Fizyczne roboty | NOT_APPLICABLE dla symulatora |
| ROS 1 | UNSUPPORTED |

Historyczny model uzyskał PASS w [ROS Monitor](https://github.com/MatPomGit/app-ros-monitor/actions/runs/46160863248/job/141027639708). Pierwszy pakiet ma już osobny dowód; nowy obraz wymaga ponownego CI.
