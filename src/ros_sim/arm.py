"""Educational planar two-revolute-joint model and forward kinematics."""
import math
from xml.etree import ElementTree as ET

JOINTS = ("shoulder", "elbow")
JOINT_TOPIC = "/monitor_sim/joint_states"
LENGTHS = (0.35, 0.30)
LIMIT = 1.57


def forward_kinematics(q1, q2):
    if not all(math.isfinite(q) for q in (q1, q2)):
        raise ValueError("Nonfinite joint angle")
    a, b = LENGTHS
    return (a*math.cos(q1)+b*math.cos(q1+q2),
            a*math.sin(q1)+b*math.sin(q1+q2))


def arm_model():
    model = ET.fromstring(
        '<model name="monitor_arm"><link name="pedestal">'
        '<pose>0 0 0.15 0 0 0</pose><inertial><mass>5</mass>'
        '<inertia><ixx>0.1</ixx><iyy>0.1</iyy><izz>0.1</izz></inertia></inertial>'
        '<collision name="collision"><geometry><box><size>0.2 0.2 0.3</size></box></geometry></collision>'
        '<visual name="visual"><geometry><box><size>0.2 0.2 0.3</size></box></geometry></visual>'
        '</link><joint name="anchor" type="fixed"><parent>world</parent><child>pedestal</child></joint></model>')
    for i, (name, parent, length, x, z) in enumerate((
        ("shoulder", "pedestal", LENGTHS[0], 0, 0.36),
        ("elbow", "upper", LENGTHS[1], LENGTHS[0], 0.42),
    )):
        child = ("upper", "forearm")[i]
        link = ET.fromstring(
            f'<link name="{child}"><pose>{x} 0 {z} 0 0 0</pose>'
            f'<inertial><pose>{length/2} 0 0 0 0 0</pose><mass>0.4</mass>'
            '<inertia><ixx>0.001</ixx><iyy>0.006</iyy><izz>0.006</izz></inertia></inertial>'
            f'<collision name="collision"><pose>{length/2} 0 0 0 0 0</pose>'
            f'<geometry><box><size>{length} 0.045 0.045</size></box></geometry></collision>'
            f'<visual name="visual"><pose>{length/2} 0 0 0 0 0</pose>'
            f'<geometry><box><size>{length} 0.045 0.045</size></box></geometry></visual></link>')
        model.append(link)
        model.append(ET.fromstring(
            f'<joint name="{name}" type="revolute"><parent>{parent}</parent><child>{child}</child>'
            f'<axis><xyz>0 0 1</xyz><limit><lower>{-LIMIT}</lower><upper>{LIMIT}</upper>'
            '<effort>5</effort><velocity>2</velocity></limit><dynamics><damping>0.2</damping></dynamics>'
            '</axis></joint>'))
        model.append(ET.fromstring(
            '<plugin filename="gz-sim-joint-position-controller-system" '
            'name="gz::sim::systems::JointPositionController">'
            f'<joint_name>{name}</joint_name><topic>/monitor_sim/arm/{name}/position</topic>'
            '<p_gain>5</p_gain><i_gain>0</i_gain><d_gain>0.3</d_gain>'
            '<cmd_min>-5</cmd_min><cmd_max>5</cmd_max></plugin>'))
    model.append(ET.fromstring(
        '<plugin filename="gz-sim-joint-state-publisher-system" name="gz::sim::systems::JointStatePublisher">'
        f'<topic>{JOINT_TOPIC}</topic><joint_name>shoulder</joint_name><joint_name>elbow</joint_name></plugin>'))
    return model
