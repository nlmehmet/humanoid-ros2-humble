# Learning progress

2026-12-13 — Verified [simulated cart motion](../docs/lessons/humble-control.md) using intermediate and endpoint joint feedback in both directions.

Next lesson: ROS 2 fundamentals, environment verification and a small publisher/subscriber exercise. Record concepts, exercises, actual results and remaining questions after each lesson.

2026-12-13 — Built the pitch rig and verified both directions plus zero hold. Lessons 01–03 cover the graph, rigid bodies and state feedback. Exercises remain available for the learner.

2026-12-13 — [Planar leg](../docs/lessons/04-leg.md) passed the kinematics grid and four Gazebo waypoints.

2026-12-13 — Lesson 05 verifies free standing, one feedback correction and a two-foot step sequence on a flat floor. See the measured results in docs/lessons/05-biped.md.

2026-12-13 — Lessons 06–12 and measured gait plots are available. The ten-step demonstration is quasi-static. Local GUI exercises remain pending.

Release lab — Compare the transfer estimator in docs/release-protocol.md with a single sample. Trace the pose clock, contact stamps and force stamps separately. Exercises and GUI review remain with the learner.

Release study — [13 Continuous stepping](../docs/lessons/13-continuous.md) derives the trajectory and force balance. The [workbook](../docs/study.md) links the earlier lessons to code and includes worked solutions. No learner completion or local GUI verification is implied.

The release capstone can be checked against the measured 43/60 instantaneous bilateral transfers and 60/60 short-window transfers. See the release report for the limitations of pressure and support estimates. Owner study remains pending.

[Graphical walk study](../evidence/local-v0.1.0/README.md) — Compare torso-fixed RViz articulation with world-frame Gazebo travel. Divide 1.77695 m by 50.295 simulated seconds and check the mean speed against the report. Explain why missing hull margins cannot be treated as zero.

[15 · Learning an ankle correction](../docs/lessons/15-ai-balance.md) covers the observation, action limits, PPO reward and the difference between staying upright and settling. The exercise uses measured +4 N s trials. Lesson 14 lives on the separate wrench-validation branch.

[16 · Residual walking](../docs/lessons/16-residual-walking.md) covers the controller inputs, contact checks and the difference between lower peak tilt and faster travel. Compare the trial CSV with the measured MuJoCo replay.

Wrench validation — [14 Checking the ankle wrench](../docs/lessons/14-wrench-validation.md) compares the observer with an analytic load on a tilted accelerating foot and explains how load weighting and contact state affect the pressure centre.

[Integrated walk](../docs/integrated.md) connects gait timing, measured joint ranges, learned corrections and foot loads. Compare motion.csv with support.csv. Explain why completing every transfer can coexist with missing support margins and why replay alone cannot validate the force observer.

[17 · Steering between transfers](../docs/lessons/17-live-control.md) distinguishes the input watchdog from gait time. Derive the closing speed and compare the predicted settling time with the first hold in commands.csv. Physical gamepad testing remains open.


2026-12-16 — [Lesson 18](../docs/lessons/18-wheels.md) derives the wheel speeds for forward, pivot and combined commands and separates communication delay from braking.

2026-12-16 — Measured both elbow angles during driving and after reset. Negative rotation about the local Y axis brings each downward forearm forward.

2026-12-16 — Checked solid cylinder and sphere inertia, joint feedback and residual distance after a timed forward and reverse maneuver in Gazebo.

2026-12-16 — [Lesson 18](../docs/lessons/18-wheels.md) now compares a native key release with a Space stop. The Fortress test measured braking times of 0.540 and 0.548 simulated seconds respectively.
