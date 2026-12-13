"""Align ankle signals in simulation time. Preserve the original observer for regression."""
from collections import defaultdict, deque

import numpy as np
from ros_gz_interfaces.msg import Contacts

SIDES = ('left', 'right')


def stamp(msg):
    t = msg.header.stamp
    return t.sec + t.nanosec * 1e-9


class PairUnavailable(RuntimeError):
    pass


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
        # A missed DDS delivery can leave a hole at the latest epoch.
        # Search backward only inside the freshness budget. Never widen skew.
        first, second = SIDES
        for left in reversed(self.buffers[first]):
            if abs(now - stamp(left)) > .08:
                continue
            right = min(self.buffers[second], key=lambda msg: abs(stamp(msg)-stamp(left)))
            if abs(now-stamp(right)) <= .08 and abs(stamp(left)-stamp(right)) <= .010001:
                loads = {first: left, second: right}
                break
        else:
            raise PairUnavailable('No fresh synchronized ankle pair')
        for side, load in loads.items():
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
