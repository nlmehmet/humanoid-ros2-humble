"""Quasi-static two-step experiment. Coordinates are in metres."""
import math
from pathlib import Path

if __package__:
    from .leg import inverse
else:
    from leg import inverse


def posture(names, shift, height, left, right):
    angles = dict.fromkeys(names, 0.)
    for side, (x, lift) in zip(('left', 'right'), (left, right)):
        roll = math.atan2(-shift, height - lift)
        hip, knee = inverse(x, -math.hypot(height - lift, shift))
        for joint, angle in zip(('hip_roll', 'thigh', 'shin', 'ankle', 'foot'),
                                (roll, hip, knee, -hip - knee, -roll)):
            angles[f'{side}_{joint}_joint'] = angle
    return [angles[name] for name in names]


def world_foot(root, foot):
    p = foot.translation
    q = root.rotation
    # Rotate the link origin by the model quaternion before adding translation.
    tx = 2 * (q.y*p.z - q.z*p.y)
    ty = 2 * (q.z*p.x - q.x*p.z)
    tz = 2 * (q.x*p.y - q.y*p.x)
    return (root.translation.x + p.x + q.w*tx + q.y*tz - q.z*ty,
            root.translation.z + p.z + q.w*tz + q.x*ty - q.y*tx)


def main():
    import rclpy
    import yaml
    from ament_index_python.packages import get_package_share_directory
    from sensor_msgs.msg import JointState
    from tf2_msgs.msg import TFMessage
    from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

    config = Path(get_package_share_directory('joint_lab')) / 'config/body.yaml'
    names = yaml.safe_load(config.read_text())['body_controller']['ros__parameters']['joints']
    rclpy.init()
    node = rclpy.create_node('gait_probe')
    pub = node.create_publisher(JointTrajectory, '/body_controller/joint_trajectory', 10)
    poses = {}
    now = None
    frame_time = None

    def state(msg):
        nonlocal now
        if set(msg.name) == set(names):
            now = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9

    def observe(msg):
        nonlocal frame_time
        frame_time = now
        poses.update({item.child_frame_id: item.transform for item in msg.transforms})

    node.create_subscription(JointState, '/joint_states', state, 1)
    node.create_subscription(TFMessage, '/world/empty/dynamic_pose/info', observe, 1)
    while frame_time is None or 'right_foot' not in poses or not pub.get_subscription_count():
        rclpy.spin_once(node)

    def hold(label, duration):
        end = now + duration
        while now < end:
            rclpy.spin_once(node)
            if frame_time is None or now - frame_time > 0.25:
                raise RuntimeError('Stale world pose')
            root = poses['humanoid']
            q = root.rotation
            tilt = 2 * math.asin(min(1., math.hypot(q.x, q.y)))
            if tilt > 0.15 or root.translation.z < 0.53:
                raise RuntimeError((label, tilt, root.translation.z))
        p = root.translation
        feet = [world_foot(root, poses[side+'_foot']) for side in ('left', 'right')]
        print(label, 'torso', round(p.x, 4), round(p.y, 4), round(p.z, 4),
              'tilt', round(tilt, 4), 'feet', feet, flush=True)
        return p.x, feet

    def command(label, angles):
        point = JointTrajectoryPoint(positions=angles)
        point.time_from_start.sec = 2
        pub.publish(JointTrajectory(joint_names=names, points=[point]))
        return hold(label, 2.3)

    initial, resting = hold('stand', 3)
    if abs(poses['humanoid'].translation.z - .66) > .01:
        raise RuntimeError('Unexpected standing height')

    def pitch():
        q = poses['humanoid'].rotation
        return math.asin(2 * (q.w*q.y - q.z*q.x))

    # Apply a common ankle bias, then cancel measured torso pitch.
    angles = [0.] * len(names)
    ankles = [names.index(side + '_ankle_joint') for side in ('left', 'right')]
    for i in ankles:
        angles[i] = .04
    command('lean', angles)
    measured = pitch()
    if not .025 < abs(measured) < .06:
        raise RuntimeError(('Missing lean', measured))
    for i in ankles:
        angles[i] += measured
    command('level', angles)
    if abs(pitch()) > .005:
        raise RuntimeError(('Residual pitch', pitch()))

    phases = [
        ('bend', 0., (0., 0.), (0., 0.)),
        ('load left', .08, (0., 0.), (0., 0.)),
        ('lift right', .08, (0., 0.), (.03, .035)),
        ('land right', .08, (0., 0.), (.06, 0.)),
        ('centre', 0., (-.03, 0.), (.03, 0.)),
        ('load right', -.08, (-.06, 0.), (0., 0.)),
        ('lift left', -.08, (-.03, .035), (0., 0.)),
        ('land left', -.08, (0., 0.), (0., 0.)),
        ('recover', 0., (0., 0.), (0., 0.)),
    ]
    for label, shift, left, right in phases:
        x, feet = command(label, posture(names, shift, .55, left, right))
        if abs(poses['humanoid'].translation.y - shift) > .015:
            raise RuntimeError('Weight shift outside tolerance')
        for i, (_, lift) in enumerate((left, right)):
            if abs(feet[i][1] - .06 - lift) > .012:
                raise RuntimeError('Foot height outside tolerance')
    if x - initial < .04 or any(a[0] - b[0] < .04 for a, b in zip(feet, resting)):
        raise RuntimeError('Insufficient forward travel')
    rclpy.shutdown()


if __name__ == '__main__':
    main()
