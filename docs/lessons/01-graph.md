# 1 · Follow a command through ROS 2

A node is a participant in a computation graph. A process can host several nodes. In this lab Gazebo hosts the control plugin and controller manager. The Python probe runs in a separate process. DDS discovers participants and matches publishers to subscribers by topic, message type and compatible quality of service (QoS).

```mermaid
flowchart LR
  X[Xacro] --> R[robot_state_publisher]
  R -->|robot_description| S[create]
  S --> G[Fortress]
  P[measure.py] -->|JointTrajectory| C[pitch_controller]
  C -->|position| G
  G -->|position and velocity| B[joint_state_broadcaster]
  B -->|JointState| P
  B --> R
  R --> TF[TF transforms]
```

## Choose the interface

A topic distributes a stream. A service pairs a request with a response. An action adds goal identity, feedback, cancellation and a final result. A parameter configures one node. In this experiment a service checks controller readiness, a topic carries a trajectory, and a second topic provides independent position samples. A client that must cancel a particular trajectory could use FollowJointTrajectory.

Read `simulate.launch.py` from top to bottom. The launch description starts processes concurrently. Xacro produces XML before startup. State publisher exposes the robot description and computes transforms from joint coordinates. The creation utility subscribes to the description and inserts the model. The spawner waits for the controller manager, which appears only after the simulation plugin loads. A fixed sleep would make success depend on machine speed.

In `scripts/measure.py`, ListControllers confirms both names in the active set. A sensor-data subscriber accepts best-effort delivery. Missing data can occur under load. A 60 ms hole invalidates the current settling interval because the contract allows 50 ms. The wall-clock timeout bounds a frozen simulator. JointState timestamps measure simulated seconds, so a slow CPU alone need not inflate settling time.

## Exercise

A 1000 Hz controller runs for 2 simulated seconds at a real-time factor of 0.5. Predict the number of control updates and wall time. Would a subscriber necessarily see that many messages?

**Check:** about 2000 updates in 4 wall seconds. Publishing rate, queue depth and delivery determine observed samples. Inspect the state timestamps to measure the effective rate.

[Humble concepts](https://docs.ros.org/en/humble/Concepts/Basic.html)
