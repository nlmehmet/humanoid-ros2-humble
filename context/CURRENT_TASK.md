# Current task

Milestone 0: Establish the cloud-first development environment.

1. Select this repository in Codex Cloud and inspect the actual OS, toolchain, network access and allowed privileges.
2. Establish a reproducible ROS 2 Humble / Ubuntu 22.04 / Gazebo Fortress setup using official compatible dependencies. If native execution is incompatible, investigate a supported container or Ubuntu 22.04 CI runner; do not claim an untested setup works.
3. Verify Git checkout, ROS package tools, Gazebo server and the compatible control integration. Attempt a bounded headless smoke test; record commands, exit status, and sanitized results. If simulation cannot run, continue static checks and label runtime tests pending.
4. Prepare the first fixed-base, one-revolute-joint model, launch/test plan and English lesson. Begin implementation on a project branch once prerequisites are understood.
5. Keep local environment checks and GUI visualization pending until needed; provide exact checkout and launch instructions for the same commit. No local installations or deletions without approval.
6. Review licensing before importing any existing source or third-party assets.

Acceptance: documented cloud capabilities, reproducible setup or clearly identified blockers, and a proposed first runnable single-joint example. GitHub setup is complete; no simulation tests have been verified yet.
