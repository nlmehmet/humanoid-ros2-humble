"""Plan consecutive support transitions in a level hip frame."""
from dataclasses import dataclass
from math import sqrt

if __package__:
    from .walk import posture
else:
    from walk import posture


def smooth(t):
    t = min(1., max(0., t))
    return t**3 * (10 - 15*t + 6*t*t)


@dataclass
class Phase:
    label: str
    duration: float
    start: tuple
    end: tuple
    swing: int = -1

    def angles(self, names, elapsed):
        u = smooth(elapsed / self.duration)
        shift, height, left, right = [a + u*(b-a) for a, b in zip(self.start, self.end)]
        lift = .04 * 64 * (u * (1-u))**3
        return posture(names, shift, height, (left, lift if self.swing == 0 else 0.),
                       (right, lift if self.swing == 1 else 0.))


class Gait:
    def __init__(self):
        self.pose = (0., .60, 0., 0.)
        self.index = 0

    def transition(self, label, duration, pose, swing=-1):
        phase = Phase(label, duration, self.pose, pose, swing)
        self.pose = pose
        return phase

    def transfer(self):
        side = self.index % 2
        feet = self.pose[2:]
        shift = .075 if side == 0 else -.075
        return self.transition('double', 1.8, (shift, .55, *(x-feet[side] for x in feet)))

    def step(self, velocity):
        swing = 1 - self.index % 2
        self.index += 1
        feet = list(self.pose[2:])
        correction = max(-.008, min(.008, velocity / sqrt(9.81/.62)))
        feet[swing] = .04 + correction
        return self.transition('single', 1.6, (*self.pose[:2], *feet), swing)

    def finish(self):
        a, b = self.pose[2:]
        return self.transition('finish', 1.5, (0., .55, (a-b)/2, (b-a)/2))
