"""Run the integrated gait inside an isolated local Fortress simulation."""
import argparse
import csv
import math
import os
from pathlib import Path

import numpy as np
import rclpy

from ankle_policy import AnklePolicy
from gait import smooth
from motions import command
from qualification import Trial
from stride import COUNT, PERIOD


class IntegratedTrial(Trial):
    def __init__(self, stream, extra, audit, actor):
        super().__init__(stream, extra)
        self.actor = actor
        self.audit = csv.writer(audit)
        self.joints = ('left_shoulder', 'right_shoulder', 'left_forearm',
                       'right_forearm', 'neck_yaw', 'head')
        self.indices = [self.names.index(j + '_joint') for j in self.joints]
        self.audit.writerow(['time', 'elapsed', 'ppo_pitch', 'ppo_roll',
                             'applied_pitch', 'applied_roll', *self.joints])
        self.motion = []

    def remaining(self, elapsed):
        return COUNT * PERIOD - elapsed

    def ankle_feedback(self):
        base = np.asarray(super().ankle_feedback())
        if not hasattr(self, 'walk_start'):
            return base
        t = self.now - self.walk_start
        remaining = self.remaining(t)
        if remaining <= 0:
            return base
        gyro = self.data['imu'].angular_velocity
        delta = self.actor.correction(self.pitch, self.roll, gyro.y, gyro.x,
                                      math.pi * t / PERIOD)
        delta *= smooth(min(t, remaining) / .5)
        applied = np.clip(base + delta, -.04, .04)
        angles = self.q[self.indices]
        self.audit.writerow([self.now, t, *delta, *applied, *angles])
        self.motion.append([*(applied - base), *angles])
        return applied

    def check_motion(self):
        a = np.asarray(self.motion)
        if not len(a) or not np.isfinite(a).all():
            raise RuntimeError('Missing or invalid motion record')
        residual = np.max(np.abs(a[:, :2]), axis=0)
        ranges = np.ptp(a[:, 2:], axis=0)
        print('Peak effective PPO correction (rad)', residual)
        print('Measured ranges (deg)', dict(zip(self.joints, np.degrees(ranges).round(3).tolist())))
        if np.any(residual < 1e-6) or np.any(ranges < .01):
            raise RuntimeError('Expected active corrections and upper-body movement')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('actor', type=Path)
    args = parser.parse_args()
    if os.getenv('ROS_LOCALHOST_ONLY') != '1' or not os.getenv('IGN_PARTITION'):
        parser.error('Use an isolated local Gazebo simulation')
    actor = AnklePolicy(args.actor)
    rclpy.init()
    try:
        with (open('trial.csv', 'x') as stream, open('support.csv', 'x') as extra,
              open('motion.csv', 'x') as audit):
            trial = IntegratedTrial(stream, extra, audit, actor)
            trial.calibrate()
            trial.walk(lambda names, t: command(names, 'forward', t))
            trial.check_motion()
    finally:
        rclpy.shutdown()


if __name__ == '__main__':
    main()
