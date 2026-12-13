"""Measure simulated joint motion independently of command delivery."""
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import rclpy
import xacro
from ament_index_python.packages import get_package_share_directory
from controller_manager_msgs.srv import ListControllers
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint


def main():
    path = Path(get_package_share_directory('joint_lab')) / 'urdf/swing.urdf.xacro'
    model = ET.fromstring(xacro.process_file(str(path)).toxml())
    limits = model.find("joint[@name='pitch'][@type='revolute']/limit")
    lower, upper = (float(limits.get(key)) for key in ('lower', 'upper'))
    targets = [0.0, 0.5, -0.5, 0.0]
    if not all(lower <= q <= upper for q in targets):
        raise ValueError('Target outside model limits')

    rclpy.init()
    node = rclpy.create_node('motion_check')
    client = node.create_client(ListControllers, '/controller_manager/list_controllers')
    if not client.wait_for_service(timeout_sec=45):
        raise RuntimeError('Controller manager unavailable')
    required = {'pitch_controller', 'joint_state_broadcaster'}
    while True:
        future = client.call_async(ListControllers.Request())
        rclpy.spin_until_future_complete(node, future, timeout_sec=3)
        if future.done() and required <= {c.name for c in future.result().controller
                                          if c.state == 'active'}:
            break
        rclpy.spin_once(node, timeout_sec=0.2)

    samples = []

    def observe(msg):
        stamp = msg.header.stamp
        q = msg.position[msg.name.index('pitch')]
        if not math.isfinite(q) or not lower <= q <= upper:
            raise ValueError(q)
        samples.append((stamp.sec + stamp.nanosec * 1e-9, q))

    node.create_subscription(JointState, '/joint_states', observe, qos_profile_sensor_data)
    pub = node.create_publisher(JointTrajectory, '/pitch_controller/joint_trajectory', 10)
    while not samples or not pub.get_subscription_count():
        rclpy.spin_once(node, timeout_sec=0.2)

    for target in targets:
        start, initial = samples[-1]
        point = JointTrajectoryPoint(positions=[target])
        point.time_from_start.sec = 2
        pub.publish(JointTrajectory(joint_names=['pitch'], points=[point]))
        entered = midpoint = None
        previous = start
        while True:
            rclpy.spin_once(node)
            now, q = samples[-1]
            if now == previous:
                continue
            if now < previous or now - start > 3:
                raise RuntimeError((target, now - start, q))
            if now - previous > 0.05:
                entered = None
            previous = now
            if abs(target - initial) > 0.1:
                if abs(q - (initial + target) / 2) < 0.2 * abs(target - initial):
                    center = (initial + target) / 2
                    if midpoint is None or abs(q - center) < abs(midpoint - center):
                        midpoint = q
            error = abs(q - target)
            if error > 0.01:
                entered = None
            elif entered is None:
                entered = now
            elif now - entered >= 0.2 and now - start >= 2:
                if abs(target - initial) > 0.1 and midpoint is None:
                    raise RuntimeError('Missing intermediate feedback')
                print(f'{target=} {initial=:.6f} {midpoint=} {q=:.6f} {error=:.3e} '
                      f'settling={entered-start:.3f}s', flush=True)
                break
    rclpy.shutdown()


if __name__ == '__main__':
    main()
