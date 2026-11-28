# Instalacja

Ubuntu 24.04, ROS 2 Jazzy i Gazebo Harmonic, Python zgodny z ABI ROS. W aktywnym środowisku wymagane pakiety ros-jazzy-ros-gz-sim, ros-jazzy-ros-gz-bridge, ros-jazzy-tf2-ros-py. CI buduje przypięty obraz ROS z tymi pakietami; APT nie jest zamrożony wersjami. Nie instalujemy automatycznie na hostach użytkownika.

```bash
source /opt/ros/jazzy/setup.bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install --no-deps .
ros-sim describe
ros-sim run --domain 87 --duration 60
```

Headless domyślnie. Opcja --gui wymaga działającego systemu graficznego; niezweryfikowana w CI. Nie uruchamiaj w domenie używanej przez rzeczywiste urządzenia. Tryb motion wymaga izolowanego środowiska; marker ROS_SIM_ISOLATED jest kontrolą proceduralną, nie dowodem izolacji. Brak publicznego instalatora lub wydania.
