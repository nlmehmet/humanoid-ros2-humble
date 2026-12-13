"""Compile the existing robot description for an isolated MuJoCo experiment."""
from pathlib import Path
from xml.dom import minidom
import xml.etree.ElementTree as ET

import mujoco as mj
import xacro


URDF = Path(__file__).resolve().parents[1] / 'src/joint_lab/urdf'


def robot_description():
    # Skip the ROS package lookup in the Gazebo plugin before Xacro expansion.
    # Keep the original macros, joint geometry, mass and inertia definitions.
    doc = minidom.parse(str(URDF / 'humanoid.urdf.xacro'))
    root = doc.documentElement
    for node in list(root.childNodes):
        if node.nodeName in ('gazebo', 'ros2_control'):
            root.removeChild(node)
    include, = root.getElementsByTagName('xacro:include')
    include.setAttribute('filename', str(URDF / include.getAttribute('filename')))
    xacro.process_doc(doc)
    robot = ET.fromstring(doc.toxml())
    ET.SubElement(robot, 'link', name='world')
    base = ET.SubElement(robot, 'joint', name='base', type='floating')
    ET.SubElement(base, 'parent', link='world')
    ET.SubElement(base, 'child', link='torso')
    ET.SubElement(base, 'origin', xyz='0 0 0.66')
    return robot


def build_model():
    robot = robot_description()
    spec = mj.MjSpec.from_string(ET.tostring(robot, encoding='unicode'))
    spec.option.timestep = 0.002
    spec.option.integrator = mj.mjtIntegrator.mjINT_IMPLICITFAST
    # Adjacent joint hubs overlap in the educational model. Only test floor contact.
    for geom in spec.geoms:
        geom.conaffinity = 0
    spec.worldbody.add_geom(type=mj.mjtGeom.mjGEOM_PLANE, size=[0, 0, .1],
                            contype=0, conaffinity=1, name='floor')
    for joint in robot.findall("joint[@type='revolute']"):
        name = joint.get('name')
        limits = joint.find('limit')
        effort = float(limits.get('effort'))
        motor = spec.add_actuator(name=name, target=name,
                                  trntype=mj.mjtTrn.mjTRN_JOINT,
                                  forcelimited=True, forcerange=[-effort, effort])
        motor.set_to_position(kp=240, kv=12)
    return spec.compile()
