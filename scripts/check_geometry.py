"""Deterministic checks for support geometry and gait sequencing."""
import math
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import xacro
from geometry_msgs.msg import WrenchStamped
from ros_gz_interfaces.msg import Contacts, Contact

from alignment import Alignment, PairUnavailable
from qualification import Trial
from stride import COUNT, PERIOD, plan
from ament_index_python.packages import get_package_share_directory

from gait import Gait, smooth
from observations import hull, margin


class Geometry(unittest.TestCase):
    def test_model(self):
        path = Path(get_package_share_directory('joint_lab')) / 'urdf/humanoid.urdf.xacro'
        model = xacro.process_file(str(path), mappings={'sense': 'true'})
        root = ET.fromstring(model.toxml())
        mass = 0.
        for body in root.findall('link'):
            m = float(body.find('inertial/mass').get('value'))
            self.assertGreater(m, 0)
            mass += m
            dimensions = body.find('collision/geometry/box').get('size')
            x, y, z = map(float, dimensions.split())
            inertia = body.find('inertial/inertia')
            for axis, a, b in [('ixx', y, z), ('iyy', x, z), ('izz', x, y)]:
                self.assertAlmostEqual(float(inertia.get(axis)), m*(a*a+b*b)/12)
        self.assertAlmostEqual(mass, 10.82)
        joints = root.findall('joint')
        self.assertEqual(len(joints), 20)
        for joint in joints:
            limit = joint.find('limit')
            self.assertLessEqual(float(limit.get('lower')), 0)
            self.assertGreaterEqual(float(limit.get('upper')), 0)
            self.assertEqual(float(limit.get('velocity')), 3)
            self.assertEqual(float(limit.get('effort')), 20)

    def test_support(self):
        corners = [(-.12, -.15), (.12, -.15), (.12, .15), (-.12, .15)]
        polygon = hull(corners + corners + [(0, 0), (.12, .01)])
        self.assertEqual(polygon, corners)
        self.assertAlmostEqual(margin(polygon, (0, 0)), .12)
        self.assertAlmostEqual(margin(polygon, (.14, 0)), -.02)
        self.assertTrue(math.isnan(margin(hull([(0, 0), (1, 0)]), (0, 0))))

    def test_stride(self):
        for i in range(COUNT):
            shift, feet = plan((i+.5)*PERIOD)
            self.assertAlmostEqual(shift, (-1)**i*.071)
            self.assertAlmostEqual(feet[1-i%2][1], .043)
            self.assertEqual(feet[i%2][1], 0.)
            t = i*PERIOD
            def point(x):
                y, (left, right) = plan(x)
                return np.array([y, *left, *right])
            dt = .0001
            np.testing.assert_allclose((point(t)-point(t-dt))/dt,
                                       (point(t+dt)-point(t))/dt, atol=1e-5)
        self.assertEqual(plan(COUNT*PERIOD)[1], [(0., 0.), (0., 0.)])

    def test_alignment(self):
        sync = Alignment()
        for side, ms in zip(('left', 'right'), (90, 89)):
            load = WrenchStamped()
            load.header.stamp.nanosec = 100000000
            sync.buffers[side].append(load)
            contact = Contacts(contacts=[Contact()])
            contact.header.stamp.nanosec = ms*1000000
            sync.buffers[side+'_contact'].append(contact)
        sync.sample(.11)
        self.assertEqual(sync.paired, [1, 0])
        newer = WrenchStamped()
        newer.header.stamp.nanosec = 140000000
        sync.buffers['left'].append(newer)
        _, loads, _ = sync.sample(.15)
        self.assertEqual(loads['left'].header.stamp.nanosec, 100000000)
        with self.assertRaises(RuntimeError):
            sync.sample(.2)
        for t in (.1, .119, .14, .159, .18):
            sync.time = t
            a = sync.acceleration('left', np.array([t*t, 2*t, 1.]))
        np.testing.assert_allclose(a, [2, 0, 0], atol=1e-10)

    def test_callback_deadline(self):
        observer = SimpleNamespace(now=1., sync=Mock())
        observer.sync.sample.side_effect = [PairUnavailable(), 'received']
        with patch('qualification.rclpy.spin_once',
                   side_effect=lambda node: setattr(node, 'now', 1.01)):
            self.assertEqual(Trial.measurements(observer), 'received')
        observer.sync.sample.side_effect = [PairUnavailable(), 'too late']
        with patch('qualification.rclpy.spin_once',
                   side_effect=lambda node: setattr(node, 'now', 1.031)):
            with self.assertRaises(PairUnavailable):
                Trial.measurements(observer)

    def test_gait(self):
        self.assertEqual([smooth(t) for t in (-1, .5, 2)], [0., .5, 1.])
        gait = Gait()
        for i in range(10):
            gait.transfer()
            phase = gait.step(.2 if i % 2 else -.2)
            self.assertEqual(phase.swing, 1-i%2)
            self.assertAlmostEqual(phase.end[2+phase.swing], .048 if i%2 else .032)
            gait.finish()


if __name__ == '__main__':
    unittest.main()
