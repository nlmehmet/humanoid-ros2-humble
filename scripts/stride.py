"""Time-parametrized alternating gait, with continuous pelvic translation."""
import math

if __package__:
    from .gait import smooth
    from .walk import posture
else:
    from gait import smooth
    from walk import posture

PERIOD = 2.5
STEP = .090
COUNT = 20


def plan(t, count=COUNT):
    phase = min(count, max(0., t / PERIOD))
    i = min(count - 1, int(phase))
    u = phase - i
    # The stance foot is at i*STEP. Start and end with both feet together.
    start = max(0, i-1)
    end = min(count-1, i+1)
    swing = smooth((u-.24)/.52)
    landing = start + (end-start)*swing
    pelvis = phase - .5
    if i == 0:
        pelvis = .5*u*u
    elif i == count-1:
        pelvis = count-1 - .5*(1-u)**2
    lateral = .071 * math.sin(math.pi*phase) ** 3
    if i == 0:
        lateral *= smooth(u/.35)
    elif i == count-1:
        lateral *= smooth((1-u)/.35)
    lift = .043 * 16 * swing**2 * (1-swing)**2
    feet = [((i-pelvis)*STEP, 0.), ((landing-pelvis)*STEP, lift)]
    if i % 2:
        feet.reverse()
    return lateral, feet


def reference(names, t):
    lateral, feet = plan(t)
    return posture(names, lateral, .55, *feet)
