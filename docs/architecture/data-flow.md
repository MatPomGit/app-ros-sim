# Przepływ danych

Fizyka Gazebo generuje syntetyczne IMU, odometrię i TF2. Most publikuje standardowe typy ROS 2 lokalnie. Brak zapisu automatycznego, uploadu, uczestników i urządzeń fizycznych. Konsumenci mogą jawnie rejestrować dane, ale odpowiadają za własną retencję. Sygnał ruchu pochodzi wyłącznie z lokalnego scenariusza Gazebo w izolowanym środowisku; nie ma mostu cmd_vel z ROS.
