"""Built-in profiles; generate navigation geometry from the canonical mobile SDF."""
from pathlib import Path
from xml.etree import ElementTree as ET

WORLD = Path(__file__).parent / "worlds" / "monitor_lab.sdf"
PROFILES = ("basic", "navigation", "perception")
SCAN = "/monitor_sim/scan"
RGBD = "/monitor_sim/rgbd"
LIDAR_FRAME = "monitor_robot/base_link/navigation_lidar"
CAMERA_FRAME = "monitor_camera_optical"


def build_world(profile, directory):
    if profile not in PROFILES:
        raise ValueError("Unknown robot profile")
    if profile == "basic":
        return WORLD
    tree = ET.parse(WORLD)
    world = tree.getroot().find("world")
    world.append(ET.fromstring(
        '<plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">'
        '<render_engine>ogre2</render_engine></plugin>'))
    base = world.find("model[@name='monitor_robot']/link[@name='base_link']")
    base.append(ET.fromstring(
        '<sensor name="navigation_lidar" type="gpu_lidar">'
        '<pose>0.22 0 0.1 0 0 0</pose><always_on>true</always_on>'
        '<update_rate>10</update_rate><topic>/monitor_sim/scan</topic>'
        '<lidar><scan><horizontal><samples>181</samples><resolution>1</resolution>'
        '<min_angle>-1.57079632679</min_angle><max_angle>1.57079632679</max_angle>'
        '</horizontal></scan><range><min>0.12</min><max>12</max>'
        '<resolution>0.01</resolution></range></lidar></sensor>'))
    if profile == "perception":
        base.append(ET.fromstring(
            '<sensor name="perception_rgbd" type="rgbd_camera">'
            '<pose>0.22 0 0.18 0 0 0</pose><always_on>true</always_on>'
            '<update_rate>5</update_rate><topic>/monitor_sim/rgbd</topic>'
            '<gz_frame_id>monitor_camera_optical</gz_frame_id>'
            '<camera><optical_frame_id>monitor_camera_optical</optical_frame_id>'
            '<horizontal_fov>1.0471975512</horizontal_fov>'
            '<image><width>320</width><height>240</height><format>R8G8B8</format></image>'
            '<clip><near>0.1</near><far>10</far></clip>'
            '<depth_camera><clip><near>0.1</near><far>10</far></clip></depth_camera>'
            '</camera></sensor>'))
    # Obstacles are local geometry, not externally downloaded models.
    for name, pose, size in (
        ("front_wall", "2 0 0.5 0 0 0", "0.12 2 1"),
        ("left_wall", "0 2 0.5 0 0 0", "4 0.12 1"),
        ("right_wall", "0 -2 0.5 0 0 0", "4 0.12 1"),
    ):
        model = ET.SubElement(world, "model", name=name)
        ET.SubElement(model, "static").text = "true"
        ET.SubElement(model, "pose").text = pose
        link = ET.SubElement(model, "link", name="wall")
        for kind in ("collision", "visual"):
            item = ET.SubElement(link, kind, name=kind)
            ET.SubElement(ET.SubElement(ET.SubElement(item, "geometry"), "box"), "size").text = size
    path = Path(directory) / (profile + ".sdf")
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return path
