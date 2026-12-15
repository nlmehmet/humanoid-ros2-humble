"""Offline regression tests for the optional Gazebo walking actor."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from ankle_policy import AnklePolicy, MAX_DELTA, SHAPES, load_actor, predict


class ActorTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'weights.npz'
        self.arrays = {f'p{i}': np.zeros(shape, np.float32)
                       for i, shape in enumerate(SHAPES)}

    def test_invalid_parameters(self):
        for invalid in (np.ones((8,), np.float32),
                        np.full(SHAPES[0], np.nan, np.float32)):
            self.arrays['p0'] = invalid
            np.savez(self.path, **self.arrays)
            with self.assertRaises(ValueError):
                load_actor(self.path)

    def test_clip_and_reject_invalid_observation(self):
        self.arrays['p5'][:] = (3., -8.)
        np.savez(self.path, **self.arrays)
        actor = AnklePolicy(self.path)
        result = actor.correction(0., 0., 0., 0., 0.)
        np.testing.assert_allclose(result, [MAX_DELTA, -MAX_DELTA])
        with self.assertRaises(ValueError):
            predict(actor.params, [0.] * 7 + [np.inf])

    def test_order_and_previous_action(self):
        self.arrays['p0'][0, [0, 6]] = 1.
        self.arrays['p0'][1, 4] = 1.
        for i in (0, 1):
            self.arrays['p2'][i, i] = self.arrays['p4'][i, i] = 1.
        np.savez(self.path, **self.arrays)
        actor = AnklePolicy(self.path)
        first = actor.correction(.05, 0., 0., 0., np.pi/2)
        expected = np.tanh(np.tanh(np.float32(1.)))
        np.testing.assert_allclose(first, np.full(2, expected * MAX_DELTA))
        second = actor.correction(0., 0., 0., 0., 0.)
        np.testing.assert_allclose(second, [MAX_DELTA*np.tanh(np.tanh(expected)), 0.])


if __name__ == '__main__':
    unittest.main()
