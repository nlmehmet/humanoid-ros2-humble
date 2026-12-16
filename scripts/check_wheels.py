"""Model and command regressions. Run after sourcing install/setup.bash."""
from math import degrees
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_share_directory
import xacro
import yaml

from live_input import TIMEOUT, ZERO
from wheel_input import WheelControls, motion, HEAD, ARMS, NAMES


def packet(keys='', axes=None, enable=False, **kwargs):
    return dict(client='local', keys=keys, action='drive', axes=axes or [0, 0, 0],
                enable=enable, **kwargs)


class Input(unittest.TestCase):
    def test_key_vectors(self):
        self.assertEqual(motion(packet('W'))[0], (.42, 0., 0.))
        self.assertEqual(motion(packet('S'))[0], (-.42, 0., 0.))
        for left, right in [('A', 'D'), ('Q', 'E')]:
            self.assertEqual(motion(packet(left))[0], (0., 0., 1.2))
            self.assertEqual(motion(packet('W'+right))[0], (.42, 0., -1.2))
            self.assertEqual(motion(packet('WS'+left+right))[0], ZERO)

    def test_pad_enable_and_dead_zone(self):
        self.assertEqual(motion(packet(axes=[1,-1,1]))[0], ZERO)
        self.assertEqual(motion(packet(axes=[1,.15,-.08], enable=True))[0], ZERO)
        self.assertEqual(motion(packet(axes=[1,-1,1], enable=True))[0], (.42, 0., -1.2))
        self.assertEqual(motion(packet('S', [0,-1,0], True))[0], (-.42, 0., 0.))

    def test_loss_requires_neutral(self):
        c = WheelControls()
        self.assertFalse(c.receive(packet('W'), 0.)['armed'])
        c.receive(packet(), .01)
        c.receive(packet('W', arms='greet'), .02)
        self.assertEqual(c.sample(.03)[-1], 'greet')
        self.assertEqual(c.sample(.03+TIMEOUT), (ZERO,'timeout',False,'center','ready'))
        self.assertFalse(c.receive(packet('W'), .4)['armed'])
        self.assertTrue(c.receive(packet(), .41)['armed'])

    def test_elbow_default_and_reset(self):
        control = WheelControls()
        def check_pose(t):
            name = control.sample(t)[-1]
            self.assertEqual(name, 'ready')
            self.assertEqual(tuple(map(degrees, ARMS[name])), (0, 0, -90, 0, 0, -90))
        check_pose(0.)
        control.receive(packet(), .01)
        control.receive(packet(arms='rest'), .02)
        self.assertEqual(control.sample(.03)[-1], 'rest')
        control.receive(dict(packet(), action='stop'), .04)
        check_pose(.05)

    def test_invalid_input(self):
        for p in (packet('X'), packet(arms='unknown'), packet(head=[]),
                  packet(axes=[0,0,float('nan')]), packet(enable=1)):
            c = WheelControls()
            c.receive(packet(), 0.)
            c.receive(packet('W'), .01)
            with self.assertRaises(ValueError):
                c.receive(p, .02)
            self.assertEqual(c.sample(.03)[0], ZERO)


class Model(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        share = Path(get_package_share_directory('joint_lab'))
        path = share / 'urdf/humanoid.urdf.xacro'
        cls.config = yaml.safe_load((share / 'config/wheels.yaml').read_text())
        def load(wheels):
            return ET.fromstring(xacro.process_file(str(path), mappings=dict(
                wheels=wheels, sense='true')).toxml())
        cls.mobile, cls.walking = load('true'), load('false')

    def test_original_upper_body(self):
        self.assertEqual(len(self.walking.findall('joint')), 20)
        for name in (*NAMES, 'torso'):
            for tag in (['link', 'joint'] if name != 'torso' else ['link']):
                item = name + ('_joint' if tag == 'joint' else '')
                selector = f"{tag}[@name='{item}']"
                self.assertEqual(ET.tostring(self.mobile.find(selector)),
                                 ET.tostring(self.walking.find(selector)))
        self.assertIsNone(self.mobile.find("link[@name='left_thigh']"))

    def test_interfaces(self):
        upper = self.config['upper_controller']['ros__parameters']['joints']
        self.assertEqual(upper, [s+'_joint' for s in NAMES])
        active = {j.get('name'):j.find('command_interface').get('name')
                  for j in self.mobile.findall('ros2_control/joint')}
        expected = {k:'position' for k in upper}
        for side in ('left','right'):
            expected[side+'_wheel_joint'] = 'velocity'
        self.assertEqual(active, expected)

    def test_drive_geometry(self):
        c = self.config['drive']['ros__parameters']
        for side, sign in [('left',1),('right',-1)]:
            name, = c[side+'_wheel_names']
            joint = self.mobile.find(f"joint[@name='{name}']")
            self.assertEqual(joint.get('type'), 'continuous')
            self.assertEqual(joint.find('axis').get('xyz'), '0 1 0')
            y = float(joint.find('origin').get('xyz').split()[1])
            self.assertAlmostEqual(y, sign*c['wheel_separation']/2)
            tire = self.mobile.find(f"link[@name='{side}_wheel']/collision/geometry/cylinder")
            self.assertAlmostEqual(float(tire.get('radius')), c['wheel_radius'])
            max_speed = (c['linear.x.max_velocity'] + c['angular.z.max_velocity']*abs(y))/c['wheel_radius']
            self.assertLessEqual(max_speed, float(joint.find('limit').get('velocity')))

    def test_gestures(self):
        for head in HEAD.values():
            for arms in ARMS.values():
                self.assertEqual(len(head+arms), len(NAMES))
                for joint, angle in zip(NAMES, head+arms):
                    limit = self.mobile.find(f"joint[@name='{joint}_joint']/limit")
                    self.assertTrue(float(limit.get('lower')) <= angle <= float(limit.get('upper')))


if __name__ == '__main__':
    unittest.main()
