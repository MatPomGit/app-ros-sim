FROM ros@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6

RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-ros-gz-sim ros-jazzy-ros-gz-bridge ros-jazzy-tf2-ros-py \
    ros-jazzy-rosbag2 ros-jazzy-rosbag2-storage-default-plugins \
    python3-pip python3-setuptools python3-wheel libegl-mesa0 libgl1-mesa-dri \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY pyproject.toml .
COPY src/ros_sim ./src/ros_sim
RUN python3 -m pip install --no-build-isolation --no-deps --target /opt/ros-sim . \
    && dpkg-query -W > /opt/ros-sim/apt-packages.tsv \
    && groupadd --gid 10001 simuser \
    && useradd --uid 10001 --gid 10001 --create-home simuser

ENV PYTHONPATH=/opt/ros-sim
ENV HOME=/home/simuser
ENV ROS_DOMAIN_ID=87
ENV ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
ENV GZ_PARTITION=ros_sim
WORKDIR /home/simuser
USER 10001:10001
ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["python3", "-m", "ros_sim", "run", "--duration", "120"]
