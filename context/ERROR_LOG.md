# Error log

2026-12-13 — Adding packages.ros.org to the restricted network resolved the Jammy index HTTP 403. A ROS CLI daemon fault during readiness polling was avoided by querying ListControllers directly. See the [reproduction steps and results](../docs/lessons/humble-control.md).

For each issue, record sanitized reproduction steps, expected and actual results, root cause, fix and verification. Never publish secrets or private machine logs.

Fortress could not load gz_ros2_control-system when launched directly. Passing the ROS control package library directory via IGN_GAZEBO_SYSTEM_PLUGIN_PATH restored both controllers. The standalone run passed.

The first whole-body spawn used identical joint and link names and produced no controller. Unique _joint names restored startup. A bilateral ankle roll test produced negligible torso roll and failed its minimum-lean check. Ankle pitch excited the intended torso motion and passed the same thresholds.

Sole height alone gave false landings. Require loaded contact after re-centering. Negative transient reaction estimates require inertial compensation. The 3.2 N s stress trial failed recovery. See docs/gait-results.md.

Release pilots 1–4 — Load switched feet between observations during near-ground transfer. See docs/release-protocol.md for observed values and the review of a six-observation integral. Keep zeros for absent matches and record instantaneous coincidence separately.

3960ffd — 2/3 continuous trials stopped on freshness with a queue depth of ten. CI 49137246060 passed a single validation, demonstrating why repeated trials matter. 2c1ac52 restores depth one and retains bounded synchronization. No timestamps or failures were dropped from archived numeric runs.
