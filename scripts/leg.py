"""Sagittal coordinates relative to the hip. Positive Y is the hinge axis."""
from math import atan2, acos, cos, hypot, sin

LENGTH = 0.30


def forward(hip, knee):
    x = -LENGTH * (sin(hip) + sin(hip + knee))
    z = -LENGTH * (cos(hip) + cos(hip + knee))
    return x, z


def inverse(x, z):
    radius = hypot(x, z)
    if not 0 < radius <= 2 * LENGTH:
        raise ValueError('Outside workspace or folded singularity')
    knee = 2 * acos(radius / (2 * LENGTH))
    hip = atan2(-x, -z) - knee / 2
    if not -1 <= hip <= 1 or knee > 2:
        raise ValueError('Outside joint limits')
    return hip, knee


if __name__ == '__main__':
    from math import dist
    count = 0
    for i in range(-9, 10):
        for j in range(1, 20):
            angles = (i / 10, j / 10)
            if dist(inverse(*forward(*angles)), angles) > 1e-9:
                raise ArithmeticError(angles)
            count += 1
    for invalid in [(0, 0), (0, -0.61), (0, -0.2), (0, 0.5)]:
        try:
            inverse(*invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    print(count, 'round trips and four rejection cases passed')
