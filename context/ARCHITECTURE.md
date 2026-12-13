# Proposed architecture

Planned packages: humanoid_description (URDF/Xacro), humanoid_bringup (launch/config), humanoid_gazebo (simulation), humanoid_control (controllers), humanoid_locomotion (kinematics and gait), humanoid_tests (validation).

Motion node -> joint trajectory controller -> ros2_control -> compatible Gazebo control plugin -> simulated joints. Joint states and TF provide feedback. Architecture is provisional until validated.

The first vertical slice lives in joint_lab. Its launch file loads Xacro, publishes the description, starts Fortress, creates the entity and spawns both controllers. scripts/measure.py uses the controller service and JointState timestamps.

The leg mode adds a second pitch axis. The humanoid mode replaces the anchored rig with a floating torso and body_controller. A ros_gz_bridge stream provides model and relative link poses. scripts/walk.py composes them for world-frame checks.

Sensed mode uses a dedicated 1 ms Fortress world, IMU, two foot contacts and two ankle load cells. observations.py estimates COM, support and CoP. gait.py plans transfers and experiment.py feeds back attitude and velocity. Effort mode is confined to the pitch rig.

Release path in the same package

    stride.plan → walk.posture → Trial.send (IMU trim) → position JTC
    JointState clock → Trial.tick → Alignment → observations.estimate
    world poses + ankle wrench + sole contacts → trial.csv + support.csv

scripts/campaign starts fresh worlds. The original Lab defaults to its existing observation mode. The subclass adds timestamp pairing and foot translational acceleration compensation. The gait clock stays open loop. IMU feedback adjusts ankles continuously. Velocity-dependent landing adjustment remains in the discrete gait experiment.
