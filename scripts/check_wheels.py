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

    def test_gazebo_key_hold_release_and_brake(self):
        c = WheelControls()
        c.native(1, .01)
        self.assertEqual(c.sample(.02)[0], ZERO)  # starting with a held key
        c.native(0, .03)
        for i, k in enumerate(['W', 'S', 'A', 'D', 'WA', 'SD', 'WS', 'AD']):
            t = .04 + .02*i
            c.native(sum(1 << 'WSAD'.index(a) for a in k), t)
            self.assertEqual(c.sample(t)[:2], (motion(packet(k))[0], 'gazebo'))
        c.native(16, .21)
        self.assertEqual(c.sample(.22)[0], ZERO)
        c.native(1, .23)
        self.assertEqual(c.sample(.24)[0], ZERO)
        c.native(0, .25)
        c.native(2, .30)
        self.assertLess(c.sample(.31)[0][0], 0.)
        c.native(0, .32)
        self.assertEqual(c.sample(.33)[0], ZERO)

    def test_gazebo_timeout_and_finish(self):
        c = WheelControls()
        c.native(0, 0.)
        c.native(1, .1)
        self.assertGreater(c.sample(.2)[0][0], 0.)
        self.assertEqual(c.sample(.2+TIMEOUT)[0], ZERO)
        c.native(1, .3+TIMEOUT)
        self.assertEqual(c.sample(.3+TIMEOUT)[0], ZERO)
        c.native(0, .7)
        c.native(1, .8)
        self.assertGreater(c.sample(.81)[0][0], 0.)
        c.receive(dict(packet(), action='finish'), .82)
        self.assertEqual(c.sample(.83)[0], ZERO)
        self.assertTrue(c.sample(.83)[2])

    def test_gazebo_and_background_tabs(self):
        c = WheelControls()
        c.receive(packet(), 0.)
        c.receive(packet('S'), .01)
        c.native(0, .02)
        self.assertLess(c.sample(.03)[0][0], 0.)
        c.receive(dict(packet(), action='watch'), .04)
        self.assertEqual(c.sample(.05)[0], ZERO)
        c.native(1, .06)
        c.receive(dict(packet(), action='stop'), .07)
        self.assertGreater(c.sample(.08)[0][0], 0.)
        c.native(0, .09)
        self.assertEqual(c.sample(.10)[0], ZERO)
        self.assertTrue(c.receive(dict(packet(), client='other'), .11)['armed'])
        c.receive(dict(packet('W'), client='other'), .12)
        c.receive(dict(packet(), action='stop'), .13)
        self.assertGreater(c.sample(.14)[0][0], 0.)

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
        def load(wheels, cylindrical="true"):
            return ET.fromstring(xacro.process_file(str(path), mappings=dict(
                wheels=wheels, sense='true', cylindrical=cylindrical)).toxml())
        cls.mobile, cls.walking = load('true'), load('false')
        cls.legacy = load('true', 'false')

    def test_original_upper_body(self):
        self.assertEqual(len(self.walking.findall('joint')), 20)
        for name in (*NAMES, 'torso'):
            for tag in (['link', 'joint'] if name != 'torso' else ['link']):
                item = name + ('_joint' if tag == 'joint' else '')
                selector = f"{tag}[@name='{item}']"
                self.assertEqual(ET.tostring(self.legacy.find(selector)),
                                 ET.tostring(self.walking.find(selector)))
        self.assertIsNone(self.mobile.find("link[@name='left_thigh']"))

    def test_round_geometry_and_inertia(self):
        expected = dict(head='sphere', torso='cylinder', chassis='cylinder')
        for side in ('left','right'):
            for section in ('upper_arm','forearm'):
                expected[f'{side}_{section}']='cylinder'
        for name, shape in expected.items():
            link = self.mobile.find(f"link[@name='{name}']")
            visual = link.find('visual/geometry')[0]
            collision = link.find('collision/geometry')[0]
            self.assertEqual(visual.tag, shape)
            self.assertEqual(collision.tag, shape)
            self.assertEqual(visual.attrib, collision.attrib)
            m = float(link.find('inertial/mass').get('value'))
            r = float(visual.get('radius'))
            inertia = link.find('inertial/inertia')
            if shape == 'sphere':
                transverse = axial = .4*m*r*r
            else:
                h = float(visual.get('length'))
                transverse, axial = m*(3*r*r+h*h)/12, m*r*r/2
            for axis, value in [('ixx',transverse),('iyy',transverse),('izz',axial)]:
                self.assertAlmostEqual(float(inertia.get(axis)),value)
        self.assertIsNone(self.mobile.find("link[@name='mast']"))
        self.assertIsNone(self.mobile.find("link[@name='left_thigh']"))

    def test_round_robot_height(self):
        z=0.
        name='head'
        while name != 'base_footprint':
            joint=next(j for j in self.mobile.findall('joint') if j.find('child').get('link')==name)
            origin=joint.find('origin')
            z+=float(origin.get('xyz').split()[2])
            name=joint.find('parent').get('link')
        sphere=self.mobile.find("link[@name='head']/collision/geometry/sphere")
        self.assertAlmostEqual(z+float(sphere.get('radius')),1.15)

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
