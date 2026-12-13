"""Offline checks for the model import, control limits and trial protocol."""
import unittest

import mujoco as mj
import numpy as np
import yaml
from stable_baselines3.common.env_checker import check_env

from .balance import Balance, TimedBalance
from .evaluate import evaluate, fixed, trim
from .model import URDF


class BalanceTests(unittest.TestCase):
    def setUp(self):
        self.env = Balance()
        self.env.reset(seed=42)

    def test_import_and_controller_order(self):
        m = self.env.model
        config = yaml.safe_load((URDF.parent / 'config/body.yaml').read_text())
        names = config['body_controller']['ros__parameters']['joints']
        self.assertEqual((m.nbody, m.nq, m.nv, m.nu), (22, 27, 26, 20))
        self.assertAlmostEqual(m.body_mass.sum(), 10.82)
        self.assertEqual([m.actuator(i).name for i in range(m.nu)], names)
        for name in names:
            joint = m.joint(name)
            self.assertEqual(m.actuator(name).trnid[0], joint.id)
            self.assertTrue(joint.limited[0])
            self.assertLessEqual(joint.range[0], 0.)
            self.assertGreaterEqual(joint.range[1], 0.)
            np.testing.assert_equal(m.actuator(name).forcerange, [-20., 20.])
        for i in range(1, m.nbody):
            geom = m.geom(m.body_geomadr[i])
            self.assertEqual(geom.type[0], mj.mjtGeom.mjGEOM_BOX)
            squares = geom.size**2
            expected = m.body_mass[i] * (sum(squares) - squares) / 3
            np.testing.assert_allclose(np.sort(m.body_inertia[i]), np.sort(expected))

    def test_api_and_reset(self):
        check_env(self.env)

        def sample():
            _, info = self.env.reset(seed=73)
            return info['impulse'], [self.env.step([.1])[0] for _ in range(30)]
        impulse, states = sample()
        repeated, replay = sample()
        self.assertEqual(impulse, repeated)
        np.testing.assert_array_equal(states, replay)
        self.assertNotEqual(impulse, self.env.reset(seed=74)[1]['impulse'])

    def test_force_and_slew(self):
        env = self.env
        env.reset(options={'impulse': -2.4})
        impulse = 0.
        for i in range(30):
            env.step([1. if i == 0 else 0.])
            if i == 0:
                np.testing.assert_allclose(env.data.ctrl[env.ankles], .03)
                self.assertEqual(np.count_nonzero(env.data.ctrl), 2)
            force = env.data.xfrc_applied[env.torso, 0]
            self.assertAlmostEqual(force, -24. if 20 <= i < 25 else 0.)
            impulse += force * env.dt
        self.assertAlmostEqual(impulse, -2.4)
        self.assertAlmostEqual(env.data.time, .6)

    def test_paired_sensing(self):
        imu, full = TimedBalance(), TimedBalance(velocity=True)
        for seed in range(10):
            for env in (imu, full):
                env.reset(seed=seed)
            self.assertEqual(imu.pulse_start, full.pulse_start)
            self.assertEqual(imu.impulse, full.impulse)
        for env in (imu, full):
            env.reset(options={'start': 31, 'impulse': 1.6})
        for tick in range(40):
            small, *other = imu.step([0.])
            large, *rest = full.step([0.])
            self.assertEqual(other, rest)
            np.testing.assert_array_equal(small, large[[0, 1, 3]])
            self.assertAlmostEqual(imu.data.xfrc_applied[imu.torso, 0],
                                   16. if 31 <= tick < 36 else 0.)

    def test_invalid_inputs(self):
        for command in ([1.1], [np.nan], [1., 1.]):
            with self.assertRaises(ValueError):
                self.env.step(command)
        for pulse in (5., np.inf, np.nan):
            with self.assertRaises(ValueError):
                self.env.reset(options={'impulse': pulse})

    def test_trim_units_and_saturation(self):
        self.assertAlmostEqual(trim([1., .5, 0., 0.])[0] * .04, .009)
        self.assertEqual(trim([-10., 0., 0., 0.])[0], -1.)

    def test_quiet_stance_and_failure(self):
        self.assertEqual(evaluate(self.env, fixed, 0.)['settled'], 1)
        self.assertEqual(evaluate(self.env, fixed, 4.8)['failed'], 1)
        self.env.reset(seed=1)
        self.env.data.qpos[2] = .48
        # Isolate the height cutoff from foot contact impulses.
        self.env.model.opt.disableflags |= mj.mjtDisableBit.mjDSBL_CONTACT
        _, _, terminated, truncated, _ = self.env.step([0.])
        self.assertTrue(terminated)
        self.assertFalse(truncated)


if __name__ == '__main__':
    unittest.main()
