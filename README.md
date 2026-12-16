# Humanoid Robotics with ROS 2 Humble

**[Start the wheeled humanoid](docs/wheels.md)** · Drive, turn, pose the upper body and inspect live feedback in Gazebo.

An educational humanoid robotics project combining ROS 2, Gazebo, agentic AI, and context engineering. The goal is to understand and build a simulated humanoid incrementally, from a single controlled joint to bipedal locomotion.

## Integrated humanoid

[Drive the humanoid live](docs/teleop.md) in one Gazebo session. Use W/S to walk, A/D to sidestep, Q/E to turn and Space to settle. The browser supports standard gamepad input with LB or L1 held. Gamepad testing used synthetic input. See the [tests and limitations](docs/teleop-results.md) and [steering lesson](docs/lessons/17-live-control.md).

[Build and run the combined walk](docs/integrated.md) with ROS 2 Humble and Gazebo Fortress. The v0.1.0 planner drives the legs, a whole-body reference coordinates the upper body, a trained PPO policy adjusts ankle feedback, and the wrench observer records foot loads. Local graphical replay verified 20 transfers over 1.774 m. Many support margins were undefined. The report details the measurement limits.

[Whole-body movement](docs/lessons/13-whole-body.md) | [Mobility and recovery](docs/lessons/14-mobility.md) | [Ankle wrench tests](docs/lessons/14-wrench-validation.md)

## AI branch · balance and assisted walking

[Watch the replay and reproduce the experiment](docs/ai-walking.md) · [Walking results](evidence/ai-walk/summary.csv) · [Standing study](docs/AI_ROADMAP.md)

In MuJoCo, two PPO policies adjusted the ankles during a planned 20-step walk. Both completed all three trials, including forward and backward pushes. Compared with classical feedback, peak tilt fell by about 7–19% while nominal joint tracking error increased slightly. The integrated mode above tests a smaller residual in Gazebo. The original classical ROS 2 mode remains available.

## v0.1.0 · Cloud simulation

Three consecutive launches completed 20 alternating steps each. Measured forward travel was 1.764–1.770 m in about 50.3 simulated seconds. The floating base moves continuously with IMU feedback. The evidence supports slow classical stepping with quasi-static characteristics. A [local GUI run](evidence/local-v0.1.0/README.md) subsequently verified the release walk. Dynamic walking remains open.

[Engineering report](docs/release.md) · [Rebuild and GUI commands](docs/handoff.md) · [Study guide with solutions](docs/study.md) · [Numeric evidence](evidence/43bce33/summary.txt)

![Twenty steps in Fortress](docs/continuous.png)

## Earlier milestones

The [headless Gazebo Fortress control check](docs/lessons/humble-control.md) passed in Codex Cloud using the upstream cart demo. The custom [pitch joint](docs/lessons/acceptance.md), planar leg and 20-joint humanoid passed headless cloud tests including a slow step and catch-up.

## Sensed gait and balance

The [cloud experiment](docs/gait-results.md) recorded ten alternating quasi-static steps and 0.3924 m forward displacement. The high-impulse stress test exposed a recovery failure. Continuous dynamic walking remains a research target.

[06 Sensors](docs/lessons/06-sensors.md) · [07 Support](docs/lessons/07-support.md) · [08 LIPM and ZMP](docs/lessons/08-dynamics.md) · [09 Gait](docs/lessons/09-gait.md) · [10 Control](docs/lessons/10-control.md) · [11 Recovery](docs/lessons/11-recovery.md) · [12 Visualization](docs/lessons/12-visualization.md)

## Target environment

- Ubuntu 22.04 LTS
- ROS 2 Humble Hawksbill
- Gazebo Fortress 6.18.0 in the verified development image
- Python 3.10 and C++
- URDF/Xacro, RViz 2, ros2_control
- Git and Codex

## Roadmap

1. Verify the local development environment and establish a reproducible workspace.
2. Learn ROS nodes, topics, services, actions and TF.
3. Model one joint and a robotic leg using URDF/Xacro.
4. Spawn the model in Gazebo and implement joint control.
5. Assemble the humanoid and validate physics.
6. Learn forward/inverse kinematics and standing balance.
7. Develop and evaluate bipedal gait generation.
8. Document reproducible setup, tests and a final release.

## Development

Read [AGENTS.md](AGENTS.md) and [context/CURRENT_TASK.md](context/CURRENT_TASK.md) before implementing a change. Lessons and documentation are in English. Use small, testable changes and record test evidence.

For a local checkout:

```bash
git clone --branch feature/integrated-humanoid https://github.com/nlmehmet/humanoid-ros2-humble.git
cd humanoid-ros2-humble
```

On Linux amd64 with Docker, run `scripts/install` once to build the pinned development image. Reuse the existing cloud image when available. Run `scripts/validate` from the checkout for an isolated build and headless test. In an existing Humble container with the checkout mounted, run `scripts/build` then `scripts/test`. For a persistent server, source `install/setup.bash` after building and run `ros2 launch joint_lab simulate.launch.py`.

Study [the ROS graph](docs/lessons/01-graph.md), [mechanics](docs/lessons/02-mechanics.md) [feedback](docs/lessons/03-feedback.md), [leg kinematics](docs/lessons/04-leg.md) and [free standing and stepping](docs/lessons/05-biped.md).

## Public repository policy

Do not publish secrets, private logs, personal machine identifiers, or unlicensed third-party assets. A public repository is not an open-source license; licensing will be decided separately before redistribution.

Keep the source, required assets, and reproducibility documentation in Git. Exclude generated build output. Before final local cleanup, verify that a fresh clone can reproduce the project.
