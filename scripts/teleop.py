"""Live input for a single isolated ROS 2 / Fortress world."""
import argparse
import csv
import math
import os
from pathlib import Path
import time

import numpy as np
import rclpy
from rclpy.clock import Clock, ClockType

from ankle_policy import AnklePolicy
from gait import Gait
from integrated import IntegratedTrial
from live_gait import ZERO, opening
from live_input import Controls, Panel
from motions import SIDES
from observations import rotation
from qualification import Transfer
from stride import PERIOD
from walk import posture


def yaw(axes):
    return math.atan2(axes[1, 0], axes[0, 0])


def angle_delta(a, b):
    return math.remainder(a - b, 2 * math.pi)


class LiveTrial(IntegratedTrial):
    def check_progress(self):
        # A closed or paused world can leave spin_once waiting for joint time.
        if time.monotonic() - self.last_tick >= 10.:
            raise TimeoutError('No complete sensor tick for 10 s. Check Gazebo and ROS.')

    def tick(self):
        super().tick()
        self.last_tick = time.monotonic()

    def remaining(self, elapsed):
        # The last step is only known when we commit to bringing the feet level.
        return self.end - self.now

    def orientation(self):
        pose = {p.child_frame_id: p.transform for p in self.data['pose'].transforms}
        base = rotation(pose['humanoid'].rotation)
        self.heading = yaw(base)
        self.foot_angles = [yaw(base @ rotation(pose[s + '_foot'].rotation)) for s in SIDES]

    def sample(self, phase):
        self.tick()
        self.orientation()
        velocity, source, finished = self.controls.read(time.monotonic())
        if time.monotonic() >= self.deadline:
            velocity, source, finished = ZERO, 'limit', True
        if velocity == ZERO and self.previous != ZERO:
            self.zero_at, self.reason = self.now, source
        self.previous = velocity
        self.controls.status = dict(t=self.now, x=self.root[0], y=self.root[1],
                                    yaw=self.heading, phase=phase, steps=self.count,
                                    command=velocity, input=source,
                                    zero_at=self.zero_at, reason=self.reason)
        self.events.writerow([self.now, source, *velocity, phase, self.count,
                              *self.root[:2], self.heading])
        if source != self.source:
            print(f'{self.now:.3f} s | {source} | {velocity}')
            self.source = source
        return velocity, finished

    def swing(self, step, epoch):
        self.history.clear()
        foot = 1 - step.stance
        check = Transfer(step.stance, self.anchors[step.stance])
        before = self.foot_angles[foot]
        heading = self.heading
        self.end = math.inf if step.target else epoch + PERIOD
        phase = ('stride', 'sidestep', 'turn')[step.axis] if step.target else 'closing'
        following = None
        # As in Trial.walk, observe through the first 290 ms of double
        # support in the next step. Decide at the boundary, before that
        # window, and keep the reference moving while checking the landing.
        while self.now < epoch + PERIOD + .29:
            velocity, _ = self.sample(phase)
            t = self.now - epoch
            if step.target and t >= PERIOD and following is None:
                following = step.successor(velocity)
            preview = t + .08
            if step.target and preview > PERIOD:
                upcoming = following or step.successor(velocity)
                reference = upcoming.pose(self.names, preview - PERIOD)
            else:
                reference = step.pose(self.names, preview)
            self.send(reference, duration=.09)
            current = following.pose(self.names, t - PERIOD) if following else step.pose(self.names, t)
            self.record(phase, current)
            self.extra.writerow([self.now, self.count + 1, *self.feet[:, :2].flat,
                                 *self.sync.paired, self.sync.skew, *self.velocity])
            check.observe(self)

        if step.axis == 2:
            delta = angle_delta(self.foot_angles[foot], before)
            minimum = .05
        else:
            axis = heading + step.axis * math.pi / 2
            delta = (self.feet[foot, :2] - self.anchors[foot]) @ [math.cos(axis), math.sin(axis)]
            minimum = .025
        rms = float(np.sqrt(np.mean(np.square(self.history))))
        print(f'{self.count + 1} {phase} | {SIDES[foot]} | delta={delta:+.5f} '
              f'lift={check.peak:.5f} slip={check.slip:.5f} '
              f'loaded={bool(check.landed)} rms={rms:.5f}')
        if not (check.valid and rms <= .08 and math.copysign(1, step.advance) * delta >= minimum):
            raise RuntimeError('Support, tracking or directed swing failed')
        self.anchors[foot] = self.feet[foot, :2]
        self.count += 1
        return following

    def run_live(self, controls, events, port):
        self.controls, self.events = controls, csv.writer(events)
        self.events.writerow('t source vx vy wz phase steps x y yaw'.split())
        self.count = 0
        self.previous, self.source = ZERO, None
        self.zero_at, self.reason = None, None
        self.last_tick = time.monotonic()
        self.create_timer(.5, self.check_progress, clock=Clock(clock_type=ClockType.STEADY_TIME))
        self.calibrate()
        self.phase(Gait().transition('bend', 2., (0., .55, 0., 0.)))
        hold = posture(self.names, 0., .55, (0., 0.), (0., 0.))
        self.deadline = time.monotonic() + 900
        with Panel(port, controls) as panel:
            panel.start()
            try:
                while True:
                    velocity, finished = self.sample('hold')
                    self.send(hold)
                    self.record('hold', hold)
                    if not self.history[-1] <= .08:
                        raise RuntimeError('Hold tracking failed')
                    if finished:
                        break
                    step = opening(velocity)
                    if step:
                        self.anchors = self.feet[:, :2].copy()
                        epoch = self.walk_start = self.now
                        self.actor.previous.fill(0)
                        while step:
                            step = self.swing(step, epoch)
                            epoch += PERIOD
                        del self.walk_start
                        self.motion.clear()
            finally:
                panel.shutdown()
        print(f'Stopped after {self.count} verified transfers')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('actor', type=Path)
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    if os.getenv('ROS_LOCALHOST_ONLY') != '1' or not os.getenv('IGN_PARTITION'):
        parser.error('Use scripts/run_teleop for an isolated local simulation')
    actor = AnklePolicy(args.actor)
    rclpy.init()
    try:
        # Buffer the bounded 15-minute trial. A filesystem stall during a
        # support transfer can postpone the next trajectory command.
        mib = 1024**2
        with (open('trial.csv', 'x', buffering=32*mib) as stream,
              open('support.csv', 'x', buffering=8*mib) as extra,
              open('motion.csv', 'x', buffering=16*mib) as audit,
              open('commands.csv', 'x', buffering=8*mib) as events):
            trial = LiveTrial(stream, extra, audit, actor)
            trial.run_live(Controls(), events, args.port)
    finally:
        rclpy.shutdown()


if __name__ == '__main__':
    main()
