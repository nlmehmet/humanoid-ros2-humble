# Release goal — autonomous humanoid development

## Outcome

Deliver a reproducible, documented ROS 2 Humble / Gazebo Fortress simulated humanoid on GitHub, suitable for a final local GUI demonstration and subsequent engineering study. Use the current 20-DOF model and validated ten-step quasi-static baseline at 6ce5303 as a regression baseline; do not start over. This is an educational simulation, not hardware certification.

## Definition of done (cloud handoff)

- [ ] Preserve the existing joint, leg, kinematics, ten-step gait, sensor and routine disturbance regressions.
- [ ] Synchronize contact/wrench measurements, account for foot dynamics as feasible, and test load transfer, slip, CoM/CoP and capture-point estimates against documented evidence. Label estimates and limitations.
- [ ] Develop continuous classical locomotion with alternating support, smooth transitions, no artificial stop-and-settle after every step, and continuous feedback. Demonstrate actual floating-base movement and contact transitions. As proposed release targets, attempt at least 20 alternating steps, 0.6 m forward travel, three independent successful runs, and mean speed at least 0.03 m/s over the walking interval. Keep the existing safety/fall, tilt, clearance and slip acceptance bounds unless a justified change is explicitly reviewed. Define the test protocol before tuning. Use speed, momentum and support-transition evidence to distinguish dynamic locomotion from faster quasi-static stepping; do not label a quasi-static result dynamic.
- [ ] Repeat the bounded disturbance tests through 1.6 N s with controlled timing and documented recovery metrics; investigate the inconsistent 2.4 N s result and failed 3.2 N s case, and report repeatability, failures and the tested envelope. Do not require arbitrary high-impulse recovery or hardware-grade full-body effort control to ship an educational baseline; document these as research limitations if not achieved. Preserve the separate effort rig. No reinforcement learning is required.
- [ ] Provide working cloud headless launch, automated clean-checkout build and validation, pinned/reproducible dependencies, and GUI/RViz launch and demo instructions for the same release commit. Collect plots and telemetry from actual experiments.
- [ ] Ensure relevant tests and CI pass on the final merged revision, or explicitly record unavailable validation without claiming a pass. Review code and repository hygiene; resolve license choices requiring owner input by flagging them rather than inventing permissions.
- [ ] Prepare a versioned release/tag where authorized, final engineering report, architecture and file map, evidence table, reproduction commands, known limitations and an English study guide that links lessons to real code, mathematics, exercises and solutions. Include a concise checklist for the final local GUI review and an approval-only cleanup plan. Keep all source and evidence on GitHub.

## Iteration and stopping policy

Work autonomously in the published cloud environment, in reviewable feature branches and PRs. After each iteration, test the smallest useful hypothesis; record actual results and update context. Continue to the next independent unfinished item, rather than asking for a new prompt or stopping after a progress report. Preserve existing validated functionality. Use bounded experiments, resource-efficient methods, and do not spend money or expose private information. Ask only for a required permission, an essential owner decision, or an irreducible blocker. Do not circumvent policies, disable tests, or fabricate results.

If the active Goal runs out of budget or no reasonable path remains, leave a clean checkpoint with the exact remaining work, evidence, and resume instructions. If a release target is not met, deliver an honestly labeled partial candidate rather than marking the goal complete. Do not pursue open-ended research beyond this release scope. At cloud handoff, local GUI testing, physical hardware validation (out of scope), and computer cleanup remain explicitly separate; never delete local files or install local system software without approval.

## Final study

Teaching is deferred to the final review, not removed. Keep English educational material alongside implementation, but do not wait for the owner's responses to exercises during development.
