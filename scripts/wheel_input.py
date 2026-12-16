"""Body velocities in m/s and rad/s. Positive yaw turns left."""
from math import copysign, pi

from live_input import Controls, ZERO

NAMES = ('neck_yaw', 'head', 'left_shoulder', 'left_upper_arm', 'left_forearm',
         'right_shoulder', 'right_upper_arm', 'right_forearm')
DEFAULT_ARMS = 'ready'
# Shoulder pitch, shoulder roll and elbow flexion per side, in radians.
ARMS = {'rest': (0., 0., 0., 0., 0., 0.),
        'greet': (0., .08, -.2, -.90, -.55, -1.83),
        'reach': (-.95, .08, -.63, -.95, -.08, -.63),
        'ready': (0., 0., -pi/2) * 2}
HEAD = {'center': (0., 0.), 'left': (.75, 0.), 'right': (-.75, 0.),
        'up': (0., -.35), 'down': (0., .35)}


def axis(x):
    return copysign(max(0., abs(x) - .15) / .85, x)


def motion(packet):
    keys, axes = packet['keys'], packet['axes']
    if (type(keys) is not str or not set(keys) <= set('WSADQE')
            or type(axes) is not list or len(axes) != 3
            or not all(type(x) in (int, float) and -1 <= x <= 1 for x in axes)
            or type(packet['enable']) is not bool):
        raise ValueError('Invalid wheel input')
    if keys:
        forward = ('W' in keys) - ('S' in keys)
        turn = bool(set(keys) & set('AQ')) - bool(set(keys) & set('DE'))
        source = 'keyboard'
    elif packet['enable']:
        forward = -axis(axes[1])
        turn = -axis(axes[2])
        source = 'gamepad'
    else:
        return ZERO, 'neutral'
    return (.42 * forward, 0., 1.2 * turn), source


class WheelControls(Controls):
    def stop(self, reason):
        super().stop(reason)
        self.head, self.arms = 'center', DEFAULT_ARMS

    def decode(self, packet):
        result = motion(packet)
        for key, choices in [('head', HEAD), ('arms', ARMS)]:
            value = packet.get(key, getattr(self, key))
            if type(value) is not str or value not in choices:
                raise ValueError('Unknown posture')
            if self.armed:
                setattr(self, key, value)
        return result

    def sample(self, now):
        with self.lock:
            self.expire(now)
            return self.velocity, self.source, self.finished, self.head, self.arms
