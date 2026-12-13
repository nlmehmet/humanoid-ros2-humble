"""Measure simulated joint motion independently of command delivery."""
import math
import sys

from leg import forward, inverse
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
    leg = sys.argv[1] == 'leg'
    model = xacro.process_file(str(path), mappings={'leg': str(leg).lower()})
    root = ET.fromstring(model.toxml())
    names = ['pitch', 'knee'] if leg else ['pitch']
    bounds = []
    for name in names:
        limit = root.find(f"joint[@name='{name}'][@type='revolute']/limit")
        bounds.append((float(limit.get('lower')), float(limit.get('upper'))))
    goals = [(0, -0.55), (0.10, -0.5), (-0.10, -0.5), (0, -0.55)]
    targets = [inverse(*goal) for goal in goals] if leg else [(0.,), (0.5,), (-0.5,), (0.,)]

    def valid(q):
        return all(lo <= v <= hi for v, (lo, hi) in zip(q, bounds))

    if not all(valid(q) for q in targets):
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
        q = tuple(msg.position[msg.name.index(name)] for name in names)
        if not valid(q):
            raise ValueError(q)
        samples.append((stamp.sec + stamp.nanosec * 1e-9, q))

    node.create_subscription(JointState, '/joint_states', observe, qos_profile_sensor_data)
    pub = node.create_publisher(JointTrajectory, '/pitch_controller/joint_trajectory', 10)
    while not samples or not pub.get_subscription_count():
        rclpy.spin_once(node, timeout_sec=0.2)

    for index, target in enumerate(targets):
        start, initial = samples[-1]
        point = JointTrajectoryPoint(positions=list(target))
        point.time_from_start.sec = 2
        pub.publish(JointTrajectory(joint_names=names, points=[point]))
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
            center = tuple((a + b) / 2 for a, b in zip(initial, target))
            travel = math.dist(initial, target)
            if math.dist(q, center) < 0.2 * travel:
                if midpoint is None or math.dist(q, center) < math.dist(midpoint, center):
                    midpoint = q
            error = max(abs(a - b) for a, b in zip(q, target))
            if error > 0.01:
                entered = None
            elif entered is None:
                entered = now
            elif now - entered >= 0.2 and now - start >= 2:
                if travel > 0.1 and midpoint is None:
                    raise RuntimeError('Missing intermediate feedback')
                print(f'{target=} {midpoint=} {q=} {error=:.3e} settling={entered-start:.3f}s')
                if leg:
                    distance = math.dist(forward(*q), goals[index])
                    print(f'ankle error {distance:.3e} m')
                    if distance > 0.009:
                        raise RuntimeError('Ankle error exceeds geometric bound')
                break
    rclpy.shutdown()


if __name__ == '__main__':
    main()
