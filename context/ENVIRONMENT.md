# Environment

Cloud-first development; local computer reserved primarily for graphical simulation.

| Component | Target | Cloud verified | Local verified |
| --- | --- | --- | --- |
| Ubuntu | 22.04 | No | No |
| ROS 2 | Humble | No | No |
| Gazebo | Fortress preferred | No | No |
| Control integration | Compatible ros2_control and Gazebo plugin | No | No |
| Python | 3.10 | No | No |
| Gazebo server | Headless smoke test | No | No |
| Gazebo GUI / RViz | Local visual check | Not required | No |

Cloud environment creation and dependency installation are pending. Verify actual OS, supported runtime, resource limits and network access. Use a compatible CI runner or container if native cloud execution is unsuitable and the alternative is supported. Record reproducible setup steps and sanitized test results. Do not publish hostnames, serial numbers, private paths or raw system reports.

Use `ign gazebo -s` for Fortress server-only execution, and verify the actual installed command and world before running. No GPU or rendering support is assumed. Local visualization should use the same commit and configuration as cloud tests.
