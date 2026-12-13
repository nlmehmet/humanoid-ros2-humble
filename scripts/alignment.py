"""Align ankle signals in simulation time. Preserve the original observer for regression."""
from collections import defaultdict, deque

import numpy as np
from ros_gz_interfaces.msg import Contacts

SIDES = ('left', 'right')


def stamp(msg):
    t = msg.header.stamp
    return t.sec + t.nanosec * 1e-9


class Alignment:
    def __init__(self):
        self.buffers = defaultdict(lambda: deque(maxlen=48))
        self.centers = defaultdict(lambda: deque(maxlen=5))
        self.time = 0.

    def sample(self, now):
        self.time = now
        self.skew = 0.
        self.paired = []
        contacts = {}
        loads = {}
        # Select the newest common force epoch and the closest contact on each side.
        epoch = min(stamp(self.buffers[s][-1]) for s in SIDES)
        if abs(now - epoch) > .08:
            raise RuntimeError(('wrench age', now - epoch))
        for side in SIDES:
            load = min(self.buffers[side], key=lambda item: abs(stamp(item) - epoch))
            if abs(stamp(load) - epoch) > .010001:
                raise RuntimeError('Ankle samples out of sync')
            loads[side] = load
            foot = min(self.buffers[side+'_contact'],
                       key=lambda item: abs(stamp(item) - stamp(load)))
            delta = abs(stamp(foot) - stamp(load))
            valid = delta <= .010001 and bool(foot.contacts)
            self.paired.append(int(valid))
            contacts[side] = foot if valid else Contacts()
            if valid:
                self.skew = max(self.skew, delta)
        return contacts, loads, self

    def acceleration(self, side, center):
        history = self.centers[side]
        history.append((self.time, center))
        if len(history) < 5:
            return np.zeros(3)
        # Unequal-spacing second difference over two adjacent two-tick intervals.
        a, b, c = (history[i] for i in (0, 2, 4))
        before = (b[1]-a[1]) / (b[0]-a[0])
        after = (c[1]-b[1]) / (c[0]-b[0])
        return 2 * (after-before) / (c[0]-a[0])
