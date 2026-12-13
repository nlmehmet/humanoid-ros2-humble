"""Sagittal balance on level ground with a shared ankle pitch correction."""
import math

import gymnasium as gym
import mujoco as mj
import numpy as np

from .model import build_model


class Balance(gym.Env):
    dt = .02
    horizon = 150
    pulse_start = 20
    pulse_steps = 5
    max_impulse = 4.8

    def __init__(self):
        self.model = build_model()
        self.data = mj.MjData(self.model)
        self.torso = self.model.body('torso').id
        self.ankles = [self.model.actuator(f'{s}_ankle_joint').id for s in ('left', 'right')]
        self.substeps = round(self.dt / self.model.opt.timestep)
        self.action_space = gym.spaces.Box(-1., 1., (1,), np.float32)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (4,), np.float32)

    def _observe(self):
        d = self.data
        w, x, y, z = d.qpos[3:7]
        pitch = math.asin(np.clip(2 * (w*y - x*z), -1, 1))
        tilt = 2 * math.asin(min(1., math.hypot(x, y)))
        obs = np.array([pitch / .05, d.qvel[4], d.qvel[0] / .3,
                        d.ctrl[self.ankles[0]] / .04], dtype=np.float32)
        return obs, dict(tilt=tilt, pitch_rate=float(d.qvel[4]),
                         impulse=self.impulse, height=float(d.qpos[2]))

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        impulse = (options or {}).get('impulse')
        self.impulse = (self.np_random.uniform(-self.max_impulse, self.max_impulse)
                        if impulse is None else float(impulse))
        if not abs(self.impulse) <= self.max_impulse:
            raise ValueError('Impulse out of range')
        mj.mj_resetData(self.model, self.data)
        mj.mj_forward(self.model, self.data)
        self.steps = 0
        return self._observe()

    def step(self, action):
        if not self.action_space.contains(np.asarray(action, dtype=np.float32)):
            raise ValueError('Expected one finite ankle command in [-1, 1]')
        d = self.data
        # At most 0.03 rad per control interval (1.5 rad/s target slew).
        old = d.ctrl[self.ankles[0]]
        target = np.clip(.04 * float(action[0]), old - .03, old + .03)
        d.ctrl[self.ankles] = target
        active = self.pulse_start <= self.steps < self.pulse_start + self.pulse_steps
        d.xfrc_applied[self.torso, 0] = self.impulse / (self.pulse_steps * self.dt) if active else 0.
        mj.mj_step(self.model, d, nstep=self.substeps)
        self.steps += 1
        if not np.isfinite(d.qpos).all() or abs(d.time - self.steps*self.dt) > 1e-8:
            raise RuntimeError('Invalid state or unexpected simulation reset')
        obs, info = self._observe()
        failed = info['tilt'] > .15 or info['height'] < .53
        # The reward stays identical when the policy cannot see world velocity.
        vx = np.float32(d.qvel[0] / .3)
        cost = (info['tilt']/.05)**2 + .15*obs[1]**2 + .1*vx**2 + .02*obs[-1]**2
        reward = math.exp(-cost) - 5. * failed
        return obs, reward, failed, self.steps >= self.horizon and not failed, info


class TimedBalance(Balance):
    """Randomize pulse timing and optionally omit simulated world velocity."""

    def __init__(self, velocity=False):
        super().__init__()
        self.velocity = velocity
        if not velocity:
            self.observation_space = gym.spaces.Box(-np.inf, np.inf, (3,), np.float32)

    def _observe(self):
        obs, info = super()._observe()
        if not self.velocity:
            obs = obs[[0, 1, 3]]
        return obs, info

    def reset(self, *, seed=None, options=None):
        options = options or {}
        super().reset(seed=seed, options=options)
        start = options.get('start', self.np_random.integers(15, 66))
        if not isinstance(start, (int, np.integer)) or not 15 <= start <= 65:
            raise ValueError('Pulse start must be an integer tick in [15, 65]')
        self.pulse_start = int(start)
        if 'impulse' not in options and self.np_random.random() < .2:
            self.impulse = 0.
        return self._observe()
