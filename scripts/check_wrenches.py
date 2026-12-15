"""Compare the wrench estimator against analytic contact loads."""

import math
from types import SimpleNamespace
import unittest

import numpy as np

from observations import estimate, ground_wrench, rotation


def xyz(x=0., y=0., z=0.):
    return SimpleNamespace(x=x, y=y, z=z)


def pose(translation):
    quaternion = SimpleNamespace(x=0., y=0., z=0., w=1.)
    return SimpleNamespace(translation=xyz(*translation), rotation=quaternion)


def flat_stance(left_load, right_load, right_contact=True):
    table = {name: (1., np.zeros(3)) for name in ('left_foot', 'right_foot')}
    poses = {
        'humanoid': pose((1., 0., 0.)),
        'left_foot': pose((.2, -.1, .06)),
        'right_foot': pose((-.2, .1, .06)),
    }
    contacts = {
        'left': SimpleNamespace(contacts=[SimpleNamespace(positions=[xyz(1.2, -.1)])]),
        'right': SimpleNamespace(contacts=[SimpleNamespace(positions=[xyz(.8, .1)])]
                                 if right_contact else []),
    }
    wrenches = {
        side: SimpleNamespace(wrench=SimpleNamespace(force=xyz(z=load - 9.81), torque=xyz()))
        for side, load in (('left', left_load), ('right', right_load))
    }
    return estimate(table, poses, contacts, wrenches)


class WrenchChecks(unittest.TestCase):
    def test_tilted_and_accelerating_foot(self):
        # A (6, -3, 30) N load at (1.15, 1.94, 0) m, with +1.2 N m yaw.
        # Sensor values are expressed at the ankle in the 90-degree pitch frame.
        quarter_turn_component = math.sqrt(.5)
        axes = rotation(SimpleNamespace(x=0., y=quarter_turn_component, z=0.,
                                        w=quarter_turn_component))
        wrench = SimpleNamespace(force=xyz(-9.38, -7., 4.),
                                 torque=xyz(-.71, -4.238, -2.7))
        force, moment = ground_wrench(wrench, axes, [1., 2., .3], [1.1, 2., .3],
                                      [2., 4., 20.62])
        np.testing.assert_allclose(force, [6., -3., 30.], atol=1e-12, rtol=0.)
        np.testing.assert_allclose(moment, [58.2, -34.5, -13.89], atol=1e-12, rtol=0.)

    def test_bilateral_pressure_is_load_weighted(self):
        _, _, _, forces, _, pressure = flat_stance(30., 70.)
        np.testing.assert_allclose(forces, [[0., 0., 30.], [0., 0., 70.]])
        np.testing.assert_allclose(pressure, [.92, .04])

    def test_airborne_wrench_does_not_contribute(self):
        _, _, _, forces, points, pressure = flat_stance(30., 70., right_contact=False)
        np.testing.assert_allclose(forces, [[0., 0., 30.], [0., 0., 0.]])
        self.assertEqual(points, [(1.2, -.1)])
        np.testing.assert_allclose(pressure, [1.2, -.1])

    def test_pressure_requires_more_than_five_newtons(self):
        _, _, _, _, _, pressure = flat_stance(2., 3.)
        self.assertTrue(np.isnan(pressure).all())


if __name__ == '__main__':
    unittest.main()
