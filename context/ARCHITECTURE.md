# Proposed architecture

Planned packages: humanoid_description (URDF/Xacro), humanoid_bringup (launch/config), humanoid_gazebo (simulation), humanoid_control (controllers), humanoid_locomotion (kinematics and gait), humanoid_tests (validation).

Motion node -> joint trajectory controller -> ros2_control -> compatible Gazebo control plugin -> simulated joints. Joint states and TF provide feedback. Architecture is provisional until validated.
