"""Bounded release campaigns. Run one experiment per fresh simulation."""
from collections import deque
import csv
import math
import sys

import numpy as np
import rclpy
from ros_gz_interfaces.msg import EntityWrench

from alignment import Alignment, PairUnavailable
from experiment import Lab
from gait import Gait
from stride import COUNT, PERIOD, reference


class Transfer:
    """Accumulate evidence over one support transition."""

    def __init__(self, stance, anchor):
        self.stance = stance
        self.anchor = anchor.copy()
        self.peak = self.slip = 0.
        self.lifted = self.landed = False
        self.window = deque(maxlen=6)

    @property
    def valid(self):
        return self.lifted and self.landed and self.slip <= .01

    def observe(self, trial):
        stance, swing = self.stance, 1 - self.stance
        self.peak = max(self.peak, trial.feet[swing, 2])
        self.slip = max(self.slip, math.dist(self.anchor, trial.feet[stance, :2]))
        if (trial.feet[swing, 2] > .02 and not trial.sync.paired[swing] and trial.loads[swing] < 5
                and trial.loads[stance] > 50):
            self.lifted = True
        if self.lifted and max(abs(trial.feet[:, 2])) <= .002:
            self.window.append((trial.now, trial.loads, all(trial.sync.paired)))
            if len(self.window) == 6:
                times, loads, both = zip(*self.window)
                span = times[-1]-times[0]
                if .099999 <= span <= .15 and any(both):
                    self.landed |= min(np.trapz(loads, times, axis=0)/span) >= 5
        else:
            self.window.clear()


class Trial(Lab):
    def __init__(self, stream, extra):
        self.sync = Alignment()
        super().__init__(stream)
        self.extra = csv.writer(extra)
        self.extra.writerow('time step left_x left_y right_x right_y paired_l paired_r skew vx vy'.split())

    def listen(self, key, kind, topic):
        def receive(msg):
            self.data[key] = msg
            self.arrival[key] = self.now
            if key not in ('pose', 'imu'):
                self.sync.buffers[key].append(msg)
        # Keep only the newest DDS sample. The stamped history lives in Alignment.
        self.create_subscription(kind, topic, receive, 1)

    def measurements(self):
        # A joint clock callback can run before the two bridge callbacks.
        # Await delivery for up to two force periods, never reusing stale data.
        deadline = self.now + .020
        while True:
            try:
                return self.sync.sample(self.now)
            except PairUnavailable:
                if self.now >= deadline:
                    raise
                rclpy.spin_once(self)
                if self.now > deadline:
                    raise

    def calibrate(self):
        while not self.now:
            rclpy.spin_once(self)
        self.data.clear()
        self.sync = Alignment()
        self.tick()
        start = self.now
        while self.now - start < 1.5:
            self.tick()
            self.record('stand', np.zeros(len(self.names)))
        weight = sum(m for m, _ in self.table.values()) * 9.81
        print('static', self.com, self.cop, self.loads, self.margin)
        if not (min(self.loads) > 5 and abs(sum(self.loads)-weight) < .05*weight
                and np.linalg.norm(self.com[:2]) < .01 and np.linalg.norm(self.cop) < .01
                and self.margin > .09
                and np.linalg.norm(self.velocity)*math.sqrt(self.com[2]/9.81) < .015):
            raise RuntimeError('Static calibration failed')

    def pulses(self, levels):
        while not self.push.get_subscription_count():
            rclpy.spin_once(self)
        zero = np.zeros(len(self.names))
        epoch = self.now
        for index, force in enumerate(levels):
            scheduled = epoch + .5 + 3*index
            while self.now < scheduled:
                self.tick()
                self.send(zero, duration=.30)
                self.record('baseline', zero)
            if self.now - scheduled > .05 or min(self.loads) < 5 or abs(self.pitch) > .01:
                raise RuntimeError('Uncontrolled initial state or dispatch timing')
            pulse = EntityWrench()
            pulse.entity.name = 'humanoid'
            pulse.entity.type = pulse.entity.MODEL
            pulse.wrench.force.x = float(force)
            baseline = self.pitch
            launch = self.now
            self.push.publish(pulse)
            peak = 0.
            entered = 0.
            while self.now - launch < 2.25:
                self.tick()
                self.send(zero, duration=.30)
                self.record(f'push{force}', zero)
                peak = max(peak, abs(self.pitch-baseline))
                if abs(self.pitch) > .01:
                    entered = None
                elif entered is None:
                    entered = self.now-launch
            passed = peak > 1e-5 and entered is not None and entered <= 2 and min(self.loads) >= 5
            print('pulse', force, 'dispatch', launch, 'late', round(launch-scheduled, 5),
                  'peak', peak, 'entry', entered, 'final', self.pitch, 'pass', passed)
            if not passed:
                raise RuntimeError('Impulse outside recovery contract')

    def walk(self, reference=reference):
        self.phase(Gait().transition('bend', 2., (0., .55, 0., 0.)))
        start = self.now
        self.walk_start = start
        initial = self.root[0]
        anchors = self.feet[:, :2].copy()
        self.history.clear()
        for i in range(COUNT):
            stance = i % 2
            swing = 1 - stance
            transfer = Transfer(stance, anchors[stance])
            while self.now - start < (i+1)*PERIOD + .29:
                self.tick()
                t = self.now - start
                self.send(reference(self.names, t+.08), duration=.09)
                self.record('walk', reference(self.names, t))
                self.extra.writerow([self.now, i+1, *self.feet[:, :2].flat,
                                     *self.sync.paired, self.sync.skew, *self.velocity])
                transfer.observe(self)
            advance = self.feet[swing, 0] - anchors[swing, 0]
            print(i+1, 'x', round(self.root[0], 5), 'lift', round(transfer.peak, 5),
                  'slip', round(transfer.slip, 5), 'advance', round(advance, 5), transfer.lifted, transfer.landed)
            if not (transfer.valid and advance >= .025):
                raise RuntimeError('Support transition failed')
            anchors[swing] = self.feet[swing, :2]
        travel = self.root[0] - initial
        speed = travel/(self.now-start)
        rms = np.sqrt(np.mean(np.square(self.history)))
        print('travel', travel, 'speed', speed, 'rms', rms)
        if travel < .6 or speed < .03 or rms > .08:
            raise RuntimeError('Travel or tracking failed')
        while self.now-start < COUNT*PERIOD+1:
            self.tick()
            target = reference(self.names, COUNT*PERIOD)
            self.send(target)
            self.record('hold', target)


if __name__ == '__main__':
    rclpy.init()
    with open('trial.csv', 'w') as stream, open('support.csv', 'w') as extra:
        trial = Trial(stream, extra)
        trial.calibrate()
        cases = {'routine': [200, 400, 800, 1600], 'high24': [2400], 'high32': [3200]}
        if sys.argv[1] == 'wholebody':
            from motions import command
            trial.walk(lambda names, t: command(names, 'forward', t))
        elif sys.argv[1] == 'continuous':
            trial.walk()
        else:
            trial.pulses(cases[sys.argv[1]])
    rclpy.shutdown()
