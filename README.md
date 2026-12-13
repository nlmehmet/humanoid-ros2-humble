# Humanoid Robotics with ROS 2 Humble

An educational humanoid robotics project combining ROS 2, Gazebo, agentic AI, and context engineering. The goal is to understand and build a simulated humanoid incrementally, from a single controlled joint to bipedal locomotion.

## Status

The [headless Gazebo Fortress control check](docs/lessons/humble-control.md) passed in Codex Cloud using the upstream cart demo. The first humanoid joint model is pending.

## Target environment

- Ubuntu 22.04 LTS
- ROS 2 Humble Hawksbill
- Gazebo Fortress (preferred initial pairing; verify compatibility of installed simulator and control packages)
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
git clone https://github.com/nlmehmet/humanoid-ros2-humble.git
cd humanoid-ros2-humble
```

The repository will contain ROS 2 packages under `src/` as they are implemented. Build and launch instructions will be added after the environment and initial package are verified.

## Public repository policy

Do not publish secrets, private logs, personal machine identifiers, or unlicensed third-party assets. A public repository is not an open-source license; licensing will be decided separately before redistribution.

Keep the source, required assets, and reproducibility documentation in Git. Exclude generated build output. Before final local cleanup, verify that a fresh clone can reproduce the project.
