"""Verify foot measurements, reference continuity and control timing."""
import unittest

import numpy as np
from stable_baselines3.common.env_checker import check_env

from .walking import DT, PREP, TICKS, WALK, Walking
from .walk_eval import loads, trial


class WalkingTests(unittest.TestCase):
    def setUp(self):
        self.env = Walking(full=True)
        self.env.reset()

    def test_reference(self):
        env = self.env
        self.assertEqual(env.path.shape, (WALK + 1, 20))
        np.testing.assert_allclose(env.path[0], env.path[-1], atol=1e-12)
        self.assertLess(np.max(abs(np.diff(env.path, axis=0))), 3 * DT)
        self.assertTrue(np.all(env.path >= env.model.jnt_range[1:, 0]))
        self.assertTrue(np.all(env.path <= env.model.jnt_range[1:, 1]))
        np.testing.assert_allclose(env.soles()[:, 2], 0., atol=1e-9)

    def test_static_load_and_ankle_limit(self):
        env = self.env
        for _ in range(PREP):
            env.step([0., 0.])
        np.testing.assert_allclose(loads(env), [10.82 * 9.81 / 2] * 2, rtol=.05)
        previous = env.data.ctrl.copy()
        env.step([1., -1.])
        self.assertLessEqual(np.max(abs(env.data.ctrl-previous)), 3*DT + 1e-12)
        with self.assertRaises(ValueError):
            env.step([0., np.nan])

    def test_training_api_and_pulse(self):
        env = Walking()
        check_env(env)
        obs, _ = env.reset(seed=5, options={'impulse': -.7})
        self.assertEqual(obs.shape, (8,))
        total = 0.
        for _ in range(PREP + 4*TICKS):
            _, _, failed, truncated, _ = env.step([0., 0.])
            total += env.data.xfrc_applied[env.torso, 0] * DT
            self.assertFalse(failed)
        self.assertTrue(truncated)
        self.assertAlmostEqual(total, -.7)
        self.assertAlmostEqual(env.data.time, (PREP + 4*TICKS)*DT)

    def test_reference_walk(self):
        result, steps = trial(self.env, 'trim', None, 0.)
        self.assertEqual([s['swing'] for s in steps], ['right', 'left'] * 10)
        self.assertEqual(result['passed'], 1, result)
        self.assertEqual(result['seconds'], 50.)
        self.assertAlmostEqual(self.env.data.time, 52.)


if __name__ == '__main__':
    unittest.main()
