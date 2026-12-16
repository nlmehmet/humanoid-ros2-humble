"""Deterministic browser input and one-step reference regressions."""
import math
from pathlib import Path
import unittest

import numpy as np
import yaml

from live_gait import LIMITS, ZERO, opening
from live_input import Controls, TIMEOUT, decode
from motions import command
from stride import PERIOD
from walk import posture


def packet(keys='', axes=None, enable=False, action='drive', client='panel'):
    return dict(client=client, keys=keys, axes=[0, 0, 0] if axes is None else axes,
                enable=enable, action=action)


class InputTests(unittest.TestCase):
    def test_all_signs(self):
        for i, key in enumerate('WSADQE'):
            axis = i // 2
            sign = 1 - 2 * (i % 2)
            expected = tuple(sign * v if j == axis else 0. for j, v in enumerate(LIMITS))
            self.assertEqual(decode(packet(key)), (expected, 'keyboard'))
            axes = [0, 0, 0]
            axes[(1, 0, 2)[axis]] = -sign
            self.assertEqual(decode(packet(axes=axes))[0], ZERO)
            self.assertEqual(decode(packet(axes=axes, enable=True)), (expected, 'gamepad'))

    def test_deadzone_conflict_and_scaling(self):
        self.assertEqual(decode(packet('WSADQE'))[0], ZERO)
        self.assertEqual(decode(packet('QA'))[0], (0., LIMITS[1], 0.))
        self.assertEqual(decode(packet('', [.2, -.19, 0], True))[0], ZERO)
        x, y, w = decode(packet('', [.4, -.6, .2], True))[0]
        self.assertEqual((y, w), (0., 0.))
        self.assertTrue(.65 * LIMITS[0] < x < LIMITS[0])
        self.assertEqual(decode(packet('E', [0, -1, 0], True))[0], (0., 0., -LIMITS[2]))

    def test_invalid_controls_stop(self):
        for bad in ([2, 0, 0], [True, 0, 0], [math.nan] * 3, [0, 0], '---'):
            c = Controls()
            c.receive(packet(), 0)
            c.receive(packet('W'), .05)
            with self.assertRaises(ValueError):
                c.receive(packet(axes=bad, enable=True), .1)
            self.assertEqual(c.read(.15)[0], ZERO)
            self.assertFalse(c.armed)

    def test_watchdog_and_single_operator(self):
        c = Controls()
        self.assertFalse(c.receive(packet('W'), 0)['armed'])
        c.receive(packet(), .05)
        c.receive(packet('W'), .1)
        self.assertTrue(c.receive(packet('S', client='other'), .2)['busy'])
        self.assertEqual(c.read(.1 + TIMEOUT - .001)[0][0], LIMITS[0])
        self.assertEqual(c.read(.1 + TIMEOUT + .001), (ZERO, 'timeout', False))
        self.assertFalse(c.receive(packet('W'), .5)['armed'])
        self.assertTrue(c.receive(packet(), .55)['armed'])
        c.receive(packet('W'), .6)
        # Even without a read in the gap, held input cannot revive stale motion.
        self.assertFalse(c.receive(packet('W'), 1.)['armed'])

    def test_stop_and_finish(self):
        c = Controls()
        c.receive(packet(), 0)
        pad = packet('', [0, -1, 0], True)
        self.assertEqual(c.receive(pad, .05)['source'], 'gamepad')
        self.assertFalse(c.receive(packet(action='stop'), .1)['armed'])
        self.assertEqual(c.receive(pad, .15)['velocity'], ZERO)
        c.receive(packet(), .2)
        self.assertEqual(c.receive(pad, .25)['source'], 'gamepad')
        c.receive(packet(action='finish'), .3)
        c.receive(packet(), .35)
        c.receive(pad, .4)
        self.assertEqual(c.read(.4), (ZERO, 'finish', True))


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / 'src/joint_lab/config/body.yaml'
        cls.names = yaml.safe_load(path.read_text())['body_controller']['ros__parameters']['joints']
        cls.hold = posture(cls.names, 0., .55, (0., 0.), (0., 0.))

    def test_release_reversal_and_axis_change(self):
        self.assertIsNone(opening(ZERO))
        for key in 'WSADQE':
            step = opening(decode(packet(key))[0])
            for new in ('', *'WSADQE'):
                other = step.successor(decode(packet(new))[0])
                self.assertEqual(other.stance, 1 - step.stance)
                np.testing.assert_allclose(step.pose(self.names, PERIOD),
                                           other.pose(self.names, 0), atol=1e-12)
                if key == new and key in 'WS':
                    self.assertEqual(other.target, step.target)
                else:
                    self.assertEqual(other.target, 0.)
                    self.assertIsNone(other.successor(decode(packet(new))[0]))
                    np.testing.assert_allclose(other.pose(self.names, PERIOD), self.hold, atol=1e-12)

    def test_continuous_forward_matches_fixed_reference(self):
        v = decode(packet('W'))[0]
        step = opening(v)
        for i in range(20):
            for u in np.linspace(0, 1, 31):
                np.testing.assert_allclose(step.pose(self.names, u * PERIOD),
                                           command(self.names, 'forward', (i + u) * PERIOD),
                                           atol=1e-12)
            step = step.successor(v if i < 18 else ZERO)
        self.assertIsNone(step)

    def test_joint_limits_and_speed(self):
        for key in 'WSADQE':
            first = opening(decode(packet(key))[0])
            for step in (first, first.successor(ZERO)):
                q = np.array([step.pose(self.names, t) for t in np.linspace(0, PERIOD, 501)])
                self.assertLess(np.max(np.abs(np.diff(q, axis=0))) / .005, 3.)
                for name, values in zip(self.names, q.T):
                    lo, hi = (-2., 0.) if 'forearm' in name else (0., 2.) if 'shin' in name else (-1., 1.)
                    self.assertTrue(np.all((lo <= values) & (values <= hi)), name)


if __name__ == '__main__':
    unittest.main()
