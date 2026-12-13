"""Bounded gravity-compensated PD on the anchored pitch rig only."""
import math

import rclpy
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray


def main():
    rclpy.init()
    node = rclpy.create_node('effort_probe')
    pub = node.create_publisher(Float64MultiArray, '/torque_controller/commands', 1)
    state = []

    def receive(msg):
        i = msg.name.index('pitch')
        stamp = msg.header.stamp
        state[:] = [stamp.sec + stamp.nanosec*1e-9, msg.position[i], msg.velocity[i]]

    node.create_subscription(JointState, '/joint_states', receive, 1)
    while not state or not pub.get_subscription_count():
        rclpy.spin_once(node)
    try:
        for goal in (.25, -.25, 0.):
            start, initial, _ = state
            errors = []
            while state[0] - start < 2.5:
                rclpy.spin_once(node)
                now, q, rate = state
                reference = initial + (goal-initial)*min(1., now-start)
                torque = 3*(reference-q) - .4*rate + .6*9.81*.15*math.sin(q)
                if not math.isfinite(torque) or abs(q) > 1:
                    raise RuntimeError('Invalid effort state')
                pub.publish(Float64MultiArray(data=[max(-5., min(5., torque))]))
                if now - start > 2.25:
                    errors.append(abs(goal-q))
            print(goal, q, max(errors))
            if max(errors) > .02:
                raise RuntimeError('Effort tracking failed')
    finally:
        pub.publish(Float64MultiArray(data=[0.]))
        rclpy.shutdown()


if __name__ == '__main__':
    main()
