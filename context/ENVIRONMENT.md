# Environment

Cloud-first development; local computer reserved primarily for graphical simulation.

| Component | Target | Cloud verified | Local verified |
| --- | --- | --- | --- |
| Ubuntu | 22.04 | Yes | No |
| ROS 2 | Humble | Yes | No |
| Gazebo | Fortress preferred | Yes | No |
| Control integration | Compatible ros2_control and Gazebo plugin | Yes | No |
| Python | 3.10 | Yes | No |
| Gazebo server | Headless smoke test | Yes | No |
| Gazebo GUI / RViz | Local visual check | Not required | No |

Cloud checks ran in an Ubuntu 22.04 Docker container on Debian 13. See the [installation and joint feedback results](../docs/lessons/humble-control.md). Record reproducible setup steps and sanitized test results. Do not publish hostnames, serial numbers, private paths or raw system reports.

Use `ign gazebo -s` for Fortress server-only execution, and verify the actual installed command and world before running. No GPU or rendering support is assumed. Local visualization should use the same commit and configuration as cloud tests.

The Dockerfile pins the verified OSRF digest and four control package builds. The archive must retain those builds. The cloud run reused image f9d2a2dedbd9. Run scripts/validate to repeat the joint check.

Run scripts/validate for the single joint, analytical grid, simulated leg and biped. In an existing built workspace scripts/test accepts single, leg or humanoid. The GitHub Actions job runs on pull requests, main pushes and manual dispatch.

The retained Docker image supports the sensed and effort modes. Use scripts/test gait, push, stress or effort in a built container. The manual stress sweep can return nonzero. Matplotlib is required only for plotting.

Use [the release runbook](../docs/handoff.md) for the complete validation matrix. The routine and continuous modes use the buffered observer. high24 and high32 are bounded characterization cases with possible nonzero exits. Each scripts/campaign output directory must be new. Run only one Gazebo server on the ROS domain.
