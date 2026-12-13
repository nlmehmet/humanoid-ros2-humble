# Current task

The cf3cd56 baseline remains in the regression suite. [Cloud results](../docs/gait-results.md) cover ten alternating quasi-static steps, sensed loads, a separate effort rig and bounded impulse tests. The final 3.2 N s stress case missed the deadline.

Next, synchronize contact and wrench timestamps, compensate foot dynamics, repeat the impulse sweep with controlled timing and compare passive recovery. Establish repeatable transfer before reducing pauses toward dynamic walking. Local Gazebo and RViz verification is pending. See [lesson 12](../docs/lessons/12-visualization.md).

## Execution and handoff

Continue toward [GOALS.md](../GOALS.md) without awaiting routine milestone prompts. Record verified progress and next actions here after each increment. Prepare a cloud-ready release and final English curriculum. Keep local GUI verification and deletion pending until the owner can inspect and approve them.

## Release checkpoint after adc37b0

36ed6fb in the retained Docker image passed scripts/test continuous in pilot 5. Measured 20 swings, 1.76944 m, 0.035184 m/s and 0.010263 rad RMS. Five deterministic geometry, sequencing and synchronization checks passed with the new test file. See docs/release-protocol.md for pilot failures and the transfer metric review. Next run scripts/campaign on fresh worlds, retain every result, interpret momentum and contact estimates, validate CI and prepare the study and release package. No claim of dynamic walking.

36ed6fb campaign in /lab — 3/3 routine sweeps passed. One 2400 N trial lost synchronization at 2.877 s. Two recovered at 1.516 and 1.994 s. All three 3200 N trials failed the pitch deadline. To tolerate packet gaps use a deeper DDS queue and search buffered force pairs inside the existing 80 ms freshness and 10 ms skew bounds. The five deterministic cases including a forced missing pair passed in a fresh /paired build. Repeat on fresh worlds and keep both campaigns.

36ed6fb first batch complete — all three 20-step walks passed, 1.7645–1.7689 m in 50.294–50.309 s. The [summary](../evidence/36ed6fb/summary.txt) retains every exit including lost ankle synchronization and the three failed 3200 N pushes. The transfer table was reconstructed from matched CSV times. CI run 49136832924 passed 0255cf9. Repeat at 3960ffd.

3960ffd first fresh walk aborted in static calibration with no fresh ankle pair. The queue depth of ten can hold about 100 ms at 100 Hz, longer than the freshness budget. Restore the original depth of one while retaining bounded stamped history in Alignment. Preserve the failed run. Requalify on clean launches.

3960ffd batch complete — one walk pass, two synchronization aborts, three routine passes, 3/3 recovery at 2.4 N s and 0/3 at 3.2 N s. [Second batch](../evidence/3960ffd/summary.txt). Fresh build at 2c1ac52 passed five deterministic tests. Repeat the same campaign before release.

2c1ac52 — CI 49137533205 passed and PR #6 merged as 3f1ec8b. First walk passed, second stopped on missing fresh pair in step seven. New hypothesis: the joint clock can advance before bridge callbacks. Allow two force periods of waiting for a valid pair before taking the pose snapshot, with the same age and skew constraints. Test a fresh batch after this change.

[2c1ac52 results](../evidence/2c1ac52/summary.txt) — 2/3 walks and 2/3 routine sweeps passed. The third routine trial also stopped on synchronization. Three 2.4 N s recoveries and three 3.2 N s deadline misses. At ac166fe, run scripts/campaign in the clean /callback build. The six deterministic tests including both sides of the deadline passed with the 5093040 test file.

ac166fe first walk passed at 1.77097 m, then the second controller spawner timed out. Found an orphaned previous Gazebo process. Stopped this batch before any second-run observations. Use an init process, dedicated transport partitions and bounded shutdown before the next fresh campaign. [Partial evidence](../evidence/ac166fe/summary.txt).
