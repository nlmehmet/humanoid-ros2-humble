"""Local control and readback for the wheeled humanoid."""
import argparse
import csv
import errno
import math
import os
from pathlib import Path
import time

from ament_index_python.packages import get_package_share_directory
from builtin_interfaces.msg import Duration
from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Int32
from tf2_msgs.msg import TFMessage
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
import xacro

from live_input import Handler, Panel, ZERO
from wheel_input import ARMS, DEFAULT_ARMS, HEAD, NAMES, WheelControls

HERE = Path(__file__).resolve().parent
WHEELS = ('left_wheel', 'right_wheel')
JOINTS = [name + '_joint' for name in (*NAMES, *WHEELS)]


class WheelHandler(Handler):
    def do_GET(self):
        if self.headers.get('Host') == self.server.host:
            if self.path == '/robot.urdf':
                return self.reply(self.server.urdf, 'application/xml')
            if self.path == '/three.js':
                return self.reply(self.server.module, 'text/javascript')
            if self.path == '/three-LICENSE.txt':
                return self.reply((HERE / 'vendor/three-LICENSE.txt').read_bytes(), 'text/plain')
        return super().do_GET()


class Driver(Node):
    def __init__(self, controls):
        super().__init__('wheel_driver')
        self.drive = self.create_publisher(Twist, '/drive/cmd_vel_unstamped', 1)
        self.upper = self.create_publisher(JointTrajectory, '/upper_controller/joint_trajectory', 1)
        self.create_subscription(TFMessage, '/world/empty/dynamic_pose/info', self.pose_cb, 1)
        self.create_subscription(JointState, '/joint_states', self.joint_cb, 1)
        self.create_subscription(Int32, '/wheels/intent',
                                 lambda msg: controls.native(msg.data, time.monotonic()), 1)
        self.last_pose = self.last_joint = -math.inf
        self.t = -1.
        self.max_tilt = 0.
        self.last_goal = None

    def pose_cb(self, msg):
        for p in msg.transforms:
            if p.child_frame_id != 'wheeled':
                continue
            q, v = p.transform.rotation, p.transform.translation
            self.yaw = math.atan2(2*(q.w*q.z + q.x*q.y), 1-2*(q.y**2+q.z**2))
            self.tilt = math.acos(max(-1., min(1., 1-2*(q.x**2+q.y**2))))
            self.max_tilt = max(self.max_tilt, self.tilt)
            self.x, self.y, self.z = v.x, v.y, v.z
            self.last_pose = time.monotonic()
            break

    def joint_cb(self, msg):
        if not len(msg.velocity) == len(msg.name):
            return
        idx = {k: i for i, k in enumerate(msg.name)}
        if any(k not in idx for k in JOINTS):
            return
        self.joints = {k: msg.position[idx[k]] for k in JOINTS}
        self.rates = [msg.velocity[idx[k]] for k in JOINTS[-2:]]
        self.t = msg.header.stamp.sec + msg.header.stamp.nanosec*1.e-9
        self.last_joint = time.monotonic()

    def command(self, velocity, head, arms):
        twist = Twist()
        twist.linear.x, twist.angular.z = velocity[0], velocity[2]
        self.drive.publish(twist)
        if (head, arms) != self.last_goal:
            point = JointTrajectoryPoint(positions=list(HEAD[head] + ARMS[arms]),
                                         time_from_start=Duration(sec=1))
            self.upper.publish(JointTrajectory(joint_names=JOINTS[:-2], points=[point]))
            self.last_goal = (head, arms)

    def pump(self, duration):
        until = time.monotonic() + duration
        while (left := until - time.monotonic()) > 0:
            rclpy.spin_once(self, timeout_sec=left)

    def wait_ready(self):
        end = time.monotonic() + 25
        while time.monotonic() < end:
            self.pump(.05)
            if (time.monotonic() - min(self.last_joint, self.last_pose) < .3
                    and self.drive.get_subscription_count() and self.upper.get_subscription_count()):
                return
        raise TimeoutError('Gazebo world pose, joint feedback or controllers unavailable')

    def run(self, controls, log):
        writer = csv.writer(log)
        writer.writerow('t source linear yaw_rate x y z yaw tilt left_rad_s right_rad_s head arms'.split() + JOINTS)
        deadline = time.monotonic() + 1800
        finish_at = None
        while rclpy.ok():
            self.pump(.02)
            now = time.monotonic()
            age = now - min(self.last_pose, self.last_joint)
            velocity, source, finished, head, arms = controls.sample(now)
            if age > .4:
                with controls.lock:
                    controls.stop('stale')
                    controls.disarm_native()
                velocity, source, head, arms = ZERO, 'stale', 'center', DEFAULT_ARMS
            if age > 10:
                raise TimeoutError('No Gazebo feedback for 10 seconds. Is simulation paused?')
            if self.max_tilt > .10 or not all(math.isfinite(a) for a in
                    (self.x, self.y, self.z, self.yaw, self.tilt, *self.joints.values(), *self.rates)):
                raise RuntimeError('Tilt or invalid feedback. Inspect the simulation.')
            if finished or now > deadline:
                if finish_at is None:
                    finish_at = self.t + 1.2
                velocity, source, head, arms = ZERO, 'finish', 'center', DEFAULT_ARMS
            self.command(velocity, head, arms)
            controls.status = dict(t=self.t, x=self.x, y=self.y, yaw=self.yaw, tilt=self.tilt,
                                   peak=self.max_tilt, rates=self.rates, joints=self.joints,
                                   native=list(velocity) if source == 'gazebo' else None,
                                   head=head, arms=arms, stale=age > .4, ending=finish_at is not None)
            writer.writerow([self.t, source, velocity[0], velocity[2], self.x, self.y, self.z,
                             self.yaw, self.tilt, *self.rates, head, arms, *self.joints.values()])
            if finish_at is not None and self.t >= finish_at:
                print(f'Stopped at {self.x:.3f}, {self.y:.3f} m. Peak tilt {self.max_tilt:.6f} rad.')
                return


def open_panel(port, controls):
    try:
        return Panel(port, controls, 'wheels.html', WheelHandler)
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE or port != 8766:
            raise
        print('Port 8766 is busy. Trying port 8767.')
        return Panel(8767, controls, 'wheels.html', WheelHandler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8766)
    args = parser.parse_args()
    if os.getenv('ROS_LOCALHOST_ONLY') != '1' or not os.getenv('IGN_PARTITION', '').startswith('wheels-'):
        parser.error('Run scripts/run_wheels in an isolated world')
    rclpy.init()
    controls = WheelControls()
    node = Driver(controls)
    try:
        node.wait_ready()
        with open_panel(args.port, controls) as panel, open('drive.csv', 'x') as log:
            path = Path(get_package_share_directory('joint_lab')) / 'urdf/humanoid.urdf.xacro'
            panel.urdf = xacro.process_file(str(path), mappings={'wheels':'true', 'sense':'true'}).toxml().encode()
            panel.module = (HERE / 'vendor/three-0.170.0.js').read_bytes()
            panel.start()
            try:
                node.run(controls, log)
            finally:
                panel.shutdown()
    finally:
        if rclpy.ok():
            node.command(ZERO, 'center', DEFAULT_ARMS)
            node.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    main()
