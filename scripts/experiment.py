"""Run inside the sensed world. JointState timestamps drive the control loop."""
import csv
import math
import sys
from pathlib import Path

import numpy as np
import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import WrenchStamped
from rclpy.node import Node
from ros_gz_interfaces.msg import Contacts, EntityWrench
from sensor_msgs.msg import Imu, JointState
from tf2_msgs.msg import TFMessage
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from gait import Gait
from observations import estimate, margin, mass_table, rotation


class Lab(Node):
    def __init__(self, stream):
        super().__init__('gait_lab')
        share = Path(get_package_share_directory('joint_lab'))
        config = yaml.safe_load((share / 'config/body.yaml').read_text())
        self.names = config['body_controller']['ros__parameters']['joints']
        self.table = mass_table(share)
        self.data = {}
        self.arrival = {}
        self.now = 0.
        self.command = self.create_publisher(JointTrajectory, '/body_controller/joint_trajectory', 1)
        self.push = self.create_publisher(EntityWrench, '/world/empty/wrench', 10)
        self.create_subscription(JointState, '/joint_states', self.state, 1)
        self.listen('imu', Imu, '/imu')
        self.listen('pose', TFMessage, '/world/empty/dynamic_pose/info')
        for side in ('left', 'right'):
            self.listen(side, WrenchStamped, f'/{side}_ft')
            self.listen(side+'_contact', Contacts,
                        f'/world/empty/model/humanoid/link/{side}_foot/sensor/{side}_contact/contact')
        self.writer = csv.writer(stream)
        self.writer.writerow('time phase x y z roll pitch com_x com_y com_z cop_x cop_y margin '
                             'left_fx left_fy left_fz right_fx right_fy right_fz left_z right_z '
                             'hip_ref hip knee_ref knee rms cp_x cp_y'.split())
        self.history = []
        self.velocity = np.zeros(2)
        self.last = None

    def listen(self, key, kind, topic):
        def receive(msg):
            self.data[key] = msg
            self.arrival[key] = self.now
        self.create_subscription(kind, topic, receive, 1)

    def state(self, msg):
        positions = dict(zip(msg.name, msg.position))
        if positions.keys() >= set(self.names):
            self.q = np.array([positions[n] for n in self.names])
            self.now = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9

    def measurements(self):
        contacts = {s: self.data[s+"_contact"] if self.now - self.arrival[s+"_contact"] < .05
                    else Contacts() for s in ("left", "right")}
        return contacts, self.data, None

    def tick(self):
        start = self.now
        while self.now < start + .02 or len(self.data) < 6 or not self.command.get_subscription_count():
            rclpy.spin_once(self)
        contacts, wrenches, dynamics = self.measurements()
        poses = {p.child_frame_id: p.transform for p in self.data['pose'].transforms}
        if not poses.keys() >= set(self.table) | {'humanoid'}:
            raise RuntimeError('Incomplete link poses')
        root, com, feet, forces, polygon, cop = estimate(
            self.table, poses, contacts, wrenches, dynamics)
        self.polygon = polygon
        self.root, self.feet, self.loads = root, feet, forces[:, 2]
        self.com, self.cop, self.forces = com, cop, forces
        self.margin = margin(polygon, com)
        if self.last is not None:
            t, old = self.last
            self.velocity += min(1., (self.now-t)/.15) * ((com[:2]-old)/(self.now-t)-self.velocity)
        self.last = self.now, com[:2]
        imu = self.data['imu']
        axes = rotation(imu.orientation)
        self.pitch = math.asin(-axes[2, 0])
        self.roll = math.atan2(axes[2, 1], axes[2, 2])
        if math.hypot(self.pitch, self.roll) > .15 or root[2] < .53:
            raise RuntimeError(('fall threshold', self.now, root, self.pitch, self.roll))
        for key in ('pose', 'imu', 'left', 'right'):
            if self.now - self.arrival[key] > .25:
                raise RuntimeError(('stale', key))

    def ankle_feedback(self):
        gyro = self.data['imu'].angular_velocity
        correction = np.clip(.15*self.pitch + .003*gyro.y, -.04, .04)
        roll = np.clip(.08*self.roll + .002*gyro.x, -.04, .04)
        return correction, roll

    def send(self, reference, duration=.15):
        correction, roll = self.ankle_feedback()
        target = list(reference)
        for side in ('left', 'right'):
            target[self.names.index(side+'_ankle_joint')] += float(correction)
            target[self.names.index(side+'_foot_joint')] += float(roll)
        point = JointTrajectoryPoint(positions=target)
        point.time_from_start.nanosec = int(duration*1e9)
        self.command.publish(JointTrajectory(joint_names=self.names, points=[point]))

    def record(self, label, ref):
        rms = float(np.sqrt(np.mean((self.q-ref)**2)))
        self.history.append(rms)
        hip = self.names.index('right_thigh_joint')
        knee = self.names.index('right_shin_joint')
        capture = self.com[:2] + self.velocity * math.sqrt(self.com[2]/9.81)
        self.writer.writerow([self.now, label, *self.root, self.roll, self.pitch, *self.com,
                              *self.cop, self.margin, *self.forces.flat, *self.feet[:, 2],
                              ref[hip], self.q[hip], ref[knee], self.q[knee], rms, *capture])

    def phase(self, phase):
        start = self.now
        anchor = self.feet[:, :2].copy()
        peak = slip = 0.
        unloaded = False
        swing = phase.swing
        landing = phase.label in ('bend', 'finish')
        supported = 0
        while self.now - start < phase.duration + 1.5:
            self.tick()
            elapsed = self.now - start
            self.send(phase.angles(self.names, elapsed + .14))
            self.record(phase.label, phase.angles(self.names, elapsed))
            for i in range(2):
                if i != swing:
                    slip = max(slip, math.dist(self.feet[i, :2], anchor[i]))
            if swing >= 0:
                peak = max(peak, self.feet[swing, 2])
                unloaded |= self.loads[swing] < 5 and self.loads[1-swing] > 50 and self.feet[swing, 2] > .02
            if elapsed >= phase.duration + .45:
                if not landing:
                    break
                supported = supported + 1 if min(self.loads) >= 5 else 0
                if supported >= 3:
                    break
        print(phase.label, swing, 'xyz', self.root.round(4), 'loads', self.loads.round(2),
              'lift', round(peak, 5), 'slip', round(slip, 6), flush=True)
        if slip > .01 or (landing and supported < 3):
            raise RuntimeError('Slip or missing double contact')
        if swing >= 0 and (not unloaded or self.feet[swing, 0]-anchor[swing, 0] < .025):
            raise RuntimeError('Incomplete swing')

    def disturb(self, stress):
        while not self.push.get_subscription_count():
            rclpy.spin_once(self)
        zero = np.zeros(len(self.names))
        levels = [200., 400., 800., 1600.]
        if stress:
            levels.extend([2400., 3200.])
        for force in levels:
            message = EntityWrench()
            message.entity.name = 'humanoid'
            message.entity.type = message.entity.MODEL
            message.wrench.force.x = force
            start = self.now
            baseline = self.pitch
            self.push.publish(message)
            peak = 0.
            settled = None
            while self.now - start < 2.25:
                self.tick()
                self.send(zero, duration=.30)
                self.record(f'push{force:g}', zero)
                peak = max(peak, abs(self.pitch - baseline))
                if abs(self.pitch) > .01:
                    settled = None
                elif settled is None:
                    settled = self.now - start
            print('pulse N', force, 'peak rad', peak, 'band entry s', settled if peak > .01 else 'inside throughout', flush=True)
            if peak < 1e-5 or settled is None or settled > 2 or min(self.loads) < 5:
                raise RuntimeError('No confirmed recovery')

    def run(self, mode):
        while not self.now:
            rclpy.spin_once(self)
        self.data.clear()
        self.tick()
        start = self.now
        while self.now - start < 1:
            self.tick()
            self.record('stand', np.zeros(len(self.names)))
        weight = sum(m for m, _ in self.table.values()) * 9.81
        print('weight', weight, 'loads', self.loads, 'CoM', self.com, 'CoP', self.cop, flush=True)
        if abs(sum(self.loads)-weight) > .05*weight:
            raise RuntimeError('Load calibration')
        if mode in ('push', 'stress'):
            return self.disturb(mode == 'stress')
        initial = self.root[0]
        gait = Gait()
        self.phase(gait.transition('bend', 2., (0., .55, 0., 0.)))
        for _ in range(10):
            self.phase(gait.transfer())
            self.phase(gait.step(self.velocity[0]))
            self.phase(gait.finish())
        travel = self.root[0]-initial
        error = np.sqrt(np.mean(np.square(self.history)))
        print('travel', travel, 'rms', error, flush=True)
        if travel < .30 or error > .08:
            raise RuntimeError('Travel or tracking failure')


if __name__ == '__main__':
    rclpy.init()
    mode = sys.argv[1]
    with open(mode + '.csv', 'w') as stream:
        lab = Lab(stream)
        lab.run(mode)
    rclpy.shutdown()
