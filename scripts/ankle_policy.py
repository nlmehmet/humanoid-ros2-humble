"""Inference for the 8 -> 32 -> 32 -> 2 deterministic walking actor."""
import math

import numpy as np

SHAPES = ((32, 8), (32,), (32, 32), (32,), (2, 32), (2,))
# Transfer one quarter of the 0.012 rad MuJoCo residual to Fortress.
MAX_DELTA = .003


def load_actor(path):
    with np.load(path, allow_pickle=False) as archive:
        params = tuple(archive[f'p{i}'] for i in range(len(SHAPES)))
    for p, shape in zip(params, SHAPES):
        if p.dtype != np.float32 or p.shape != shape or not np.isfinite(p).all():
            raise ValueError('Invalid walking actor parameters')
    return params


def predict(params, obs):
    """Match the two tanh layers, mean action and Gym Box clipping."""
    w, b, u, c, v, d = params
    x = np.asarray(obs, dtype=np.float32)
    if x.shape != (8,) or not np.isfinite(x).all():
        raise ValueError('Invalid walking observation')
    with np.errstate(invalid='raise', over='raise'):
        return np.clip(v @ np.tanh(u @ np.tanh(w @ x + b) + c) + d, -1., 1.)


class AnklePolicy:
    def __init__(self, path):
        self.params = load_actor(path)
        self.previous = np.zeros(2, np.float32)

    def correction(self, pitch, roll, pitch_rate, roll_rate, phase):
        obs = [pitch/.05, roll/.05, pitch_rate, roll_rate,
               math.sin(phase), math.cos(phase), *self.previous]
        self.previous = predict(self.params, obs)
        return MAX_DELTA * self.previous.astype(float)
