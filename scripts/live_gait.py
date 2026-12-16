"""Plan one swing at a time in the heading of the robot. SI units."""
from dataclasses import dataclass
from math import cos, pi, sin

from gait import smooth
from motions import SIDES, arms, leg
from stride import PERIOD, STEP

# Open and close lateral/turn pairs. Only longitudinal strides can chain.
LIMITS = (STEP / PERIOD, .05 / (2 * PERIOD), .12 / (2 * PERIOD))
ZERO = (0., 0., 0.)


@dataclass(frozen=True)
class Step:
    axis: int
    stance: int  # 0 left, 1 right
    prior: float  # signed distance (or angle) of the previous opening
    target: float  # zero on closing steps

    @property
    def advance(self):
        return self.prior + self.target

    def successor(self, velocity):
        if not self.target:
            return None
        # Always close before reversing, crossing axes or taking another side step.
        chain = self.axis == 0 and velocity[0] * self.target > 0
        return Step(self.axis, 1 - self.stance, self.target,
                    velocity[0] * PERIOD if chain else 0.)

    def pose(self, names, elapsed):
        u = min(1., max(0., elapsed / PERIOD))
        move = smooth((u - .24) / .52)
        lift = .043 * 16 * move**2 * (1 - move)**2
        sign = 1 - 2 * self.stance
        shift = sign * .071 * sin(pi * u)**3
        if not self.prior:
            shift *= smooth(u / .35)
        if not self.target:
            shift *= smooth((1 - u) / .35)

        # Position relative to the planted foot. The old swing offset unwinds
        # as the new one grows. A closed pair ends at the neutral bent pose.
        offset = self.advance * move - self.prior
        center = .5 * offset
        if self.axis == 0:
            center = .5 * (self.target * u**2 - self.prior * (1 - u)**2)
        elif self.axis == 1:
            shift -= center * sin(pi * u)**3

        q = dict.fromkeys(names, 0.)

        def setq(link, value):
            q[link + '_joint'] = value

        for i, side in enumerate(SIDES):
            swing = i != self.stance
            delta = (offset if swing else 0.) - center
            x = y = yaw = 0.
            if self.axis == 0:
                x = delta
            elif self.axis == 1:
                y = delta
            else:
                yaw = delta
                radius = (1 - 2*i) * .08 + shift
                x = -radius * sin(yaw)
                y = radius * (1 - cos(yaw))
            z = .55
            if swing:
                z -= lift
                if self.axis == 0 and self.advance < 0:
                    z += .00035 * smooth((u - .76) / .13) * smooth((1 - u) / .11)
            leg(setq, side, x, y - shift, z, yaw)

        if self.axis == 0:
            scale = (1. if self.prior else smooth(u)) * (1. if self.target else smooth(1 - u))
            arms(setq, self.stance + u, scale, 1 if self.advance > 0 else -1)
        return [q[n] for n in names]


def opening(velocity):
    """Inputs have one nonzero component. Move the outside foot first."""
    for axis, speed in enumerate(velocity):
        if speed:
            stance = int(axis != 0 and speed > 0)
            return Step(axis, stance, 0., speed * PERIOD * (1 if axis == 0 else 2))
    return None
