"""Free-base MuJoCo stepping with bounded learned ankle corrections."""
import math

import gymnasium as gym
import mujoco as mj
import numpy as np

from scripts.gait import smooth
from scripts.stride import COUNT, PERIOD, STEP, plan
from scripts.walk import posture
from .model import build_model


DT = .02
TICKS = round(PERIOD / DT)
PREP = HOLD = round(1 / DT)
WALK = TICKS * COUNT
SIDES = ('left', 'right')


def targets(names, tick):
    """Use the release pelvis path, with separate lift, reach and landing phases."""
    t = min(max(tick, 0), WALK)
    index = min(t // TICKS, COUNT - 1)
    u = t / TICKS - index
    _, feet = plan(t * DT)
    stance = index % 2
    lateral = .085 * math.sin(math.pi * t / TICKS)
    if index == 0:
        lateral *= smooth(u / .35)
    if index == COUNT - 1:
        lateral *= smooth((1 - u) / .35)
    initial = -STEP if index else 0.
    final = STEP if index < COUNT - 1 else 0.
    reach = initial + (final - initial) * smooth((u - .365) / .27)
    lift = .043 * smooth((min(u, 1 - u) - .27) / .17)
    feet[1 - stance] = (feet[stance][0] + reach, lift)
    return posture(names, lateral, .55, *feet)


class Walking(gym.Env):
    """Training uses short prefixes. Evaluation continues through the final hold."""

    def __init__(self, full=False):
        self.full = full
        self.model = m = build_model()
        m.opt.cone = mj.mjtCone.mjCONE_ELLIPTIC
        m.opt.impratio = 10
        # Assumed motor inertia reflected to each hinge, in kg m².
        m.dof_armature[6:] = .005
        m.geom_solref[:, 0] = .015
        m.actuator_gainprm[:, 0] = 340.
        m.actuator_biasprm[:, 1:3] = [-340., -16.]
        self.data = mj.MjData(m)
        mj.mj_setConst(m, self.data)
        self.torso = m.body('torso').id
        self.feet = [m.body(s + '_foot').id for s in SIDES]
        self.ankles = [m.actuator(f'{s}_{joint}_joint').id
                       for s in SIDES for joint in ('ankle', 'foot')]
        names = [m.actuator(i).name for i in range(m.nu)]
        self.path = np.array([targets(names, i) for i in range(WALK + 1)])
        self.action_space = gym.spaces.Box(-1., 1., (2,), np.float32)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (8,), np.float32)

    def soles(self):
        d = self.data
        return d.xpos[self.feet] - .06 * d.xmat[self.feet, 2::3]

    def _observe(self):
        d = self.data
        w, x, y, z = d.qpos[3:7]
        self.tilt = 2 * math.asin(min(1., math.hypot(x, y)))
        self.pitch = math.asin(np.clip(2 * (w*y - x*z), -1, 1))
        self.roll = math.atan2(2 * (w*x + y*z), 1 - 2 * (x*x + y*y))
        phase = math.pi * min(WALK, max(self.tick, 0)) / TICKS
        return np.array([self.pitch / .05, self.roll / .05, d.qvel[4], d.qvel[3],
                         math.sin(phase), math.cos(phase), *self.action], np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        options = options or {}
        pulse = 0. if self.full else self.np_random.uniform(-1., 1.)
        self.impulse = float(options.get('impulse', pulse))
        if not abs(self.impulse) <= 1.:
            raise ValueError('Walking pulses must be within ±1 N s')
        self.start = 4 * TICKS + 60 if self.full else self.np_random.integers(TICKS, 3*TICKS)
        self.tick = -PREP
        self.action = np.zeros(2)
        d = self.data
        mj.mj_resetData(self.model, d)
        d.qpos[2] = .61
        d.qpos[7:] = d.ctrl[:] = self.path[0]
        mj.mj_forward(self.model, d)
        self.anchor = self.soles()
        return self._observe(), {}

    def step(self, action, *, feedback=True):
        action = np.asarray(action, dtype=np.float32)
        if not self.action_space.contains(action):
            raise ValueError('Expected normalized pitch and roll corrections')
        d = self.data
        t = self.tick
        if t % TICKS == 0 and t < WALK:
            self.anchor = self.soles()
        self.action = action.copy()
        correction = .012 * action.astype(float)
        if feedback:
            correction += [.15*self.pitch + .003*d.qvel[4], .08*self.roll + .04*d.qvel[3]]
        nominal = self.path[min(max(t + 1, 0), WALK)]
        target = nominal.copy()
        target[self.ankles] += np.tile(np.clip(correction, -.04, .04), 2)
        # Interpolate at 500 Hz, respecting the 3 rad/s target speed limit.
        delta = np.clip(target - d.ctrl, -3*DT, 3*DT) / 10
        active = self.start <= t < self.start + 5
        d.xfrc_applied[self.torso, 0] = self.impulse / .1 if active else 0.
        for _ in range(10):
            d.ctrl[:] += delta
            mj.mj_step(self.model, d)
        self.tick += 1
        if not np.isfinite(d.qpos).all() or abs(d.time - (self.tick + PREP)*DT) > 1e-7:
            raise RuntimeError('Invalid simulation state')
        mj.mj_forward(self.model, d)
        obs = self._observe()
        failed = self.tilt > .15 or d.qpos[2] < .53
        end = WALK + HOLD if self.full else 4*TICKS
        stance = min(max(t, 0), WALK-1) // TICKS % 2
        soles = self.soles()
        slip = np.linalg.norm((soles[stance] - self.anchor[stance])[:2])
        phase = (t % TICKS) / TICKS
        missing = 0 <= t < WALK and .44 < phase < .56 and soles[1-stance, 2] < .02
        cost = (self.tilt/.05)**2 + .25*(slip/.01)**2 + .04*np.dot(action, action)
        reward = math.exp(-cost) - .5*missing - 5.*failed
        info = dict(tilt=self.tilt, slip=float(slip), height=float(d.qpos[2]),
                    mse=float(np.mean((nominal - d.qpos[7:])**2)))
        return obs, reward, bool(failed), bool(self.tick >= end and not failed), info
