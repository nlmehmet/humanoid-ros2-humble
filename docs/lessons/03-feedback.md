# 3 · What counts as a successful move?

Read the ros2_control block beside `config/control.yaml`. The Gazebo system plugin creates the manager. Its simulated hardware component exports a position command and position and velocity state interfaces. The trajectory controller claims the command interface. The broadcaster reads state for other nodes. A matching joint name connects all four descriptions.

```text
reference → interpolate → write position → simulated plant
                ↑                              ↓
        controller update ← read joint state ← physics
                                               ↓
                                   independent test probe
```

## Reference versus observation

The manager runs a read, update, write cycle at a requested 1000 Hz. For a positions-only two-second segment the linear reference is q₀ + (q₁ − q₀)t/2. From +0.5 to −0.5 rad the slope is −0.5 rad/s and the halfway reference is zero. Specifying velocities would change interpolation. In this configuration the controller forwards position setpoints. The probe observes tracking and never sends a corrective torque.

Open `scripts/measure.py`. JointState carries parallel arrays. Looking up pitch by name survives a different joint order. The endpoint metric is |q measured − q target|. At 0.493 rad for a 0.5 rad target it equals 0.007 rad, about 2.1 mm of tip arc. It passes the instantaneous band. A later reading of 0.487 resets the dwell timer. The reported settling time starts at the command baseline and ends at entry to the qualifying band. Confirmation needs another 0.2 simulated seconds. The zero hold tests drift. It cannot prove travel.

The central interval check rejects an instantaneous endpoint jump. A sample at 0.24 rad is 48% of a move from 0 to 0.5. The reverse move crosses zero. Motion is measured from the simulator's state interface. Hardware encoder noise, backlash and contact loads need separate experiments.

## Exercises

1. A signal enters at 1.80 s, leaves at 1.94 s and re-enters at 2.02 s. If it stays inside, report settling and earliest confirmation. Answer: 2.02 s and 2.22 s.
2. At 0.5 rad/s, estimate the position error from 10 ms of delay. Answer: 0.005 rad. Explain why endpoint error can hide the delay.
3. Design a negative test with a disconnected command subscriber. Explain which wall-time bound terminates it and why no successful motion should be logged.

[Humble trajectory controller](https://control.ros.org/humble/doc/ros2_controllers/joint_trajectory_controller/doc/userdoc.html) · [Humble Gazebo integration](https://github.com/ros-controls/gz_ros2_control/tree/humble)
