# Engineering report · Humanoid v0.1.0

Educational simulation on level ground. [Commands and owner review](handoff.md) · [Study guide](study.md) · [Pre-tuning contract and estimator review](release-protocol.md) · [Earlier ten-step evidence](gait-results.md)

## What changed

The release extends main at adc37b0 and preserves the 6ce5303 regression path. The fixed pitch rig, planar IK and leg, free biped, effort rig, disturbance and ten-step tests still run. A separate experiment drives the pelvis continuously between start and braking ramps, alternating stance every 2.5 simulated seconds. IMU feedback trims ankle pitch and roll. Forward speed and landing locations are prescribed. The controller neither waits for settling after each step nor replans in response to terrain. Failed checks abort the run.

## Source map

| Path | Responsibility |
|---|---|
| [Dockerfile](../Dockerfile), [install](../scripts/install), [build](../scripts/build), [validate](../scripts/validate), [workflow](../.github/workflows/validate.yml) | Jammy/Humble image, colcon and clean validation |
| [joint_lab](../src/joint_lab) | Xacro models, collision and mass properties, sensed 1 ms world, controllers, RViz and launch |
| [test](../scripts/test), [measure](../scripts/measure.py), [leg](../scripts/leg.py), [walk](../scripts/walk.py), [effort](../scripts/effort.py) | Bounded process lifetime, feedback acceptance, IK, first steps and effort rig |
| [gait](../scripts/gait.py), [experiment](../scripts/experiment.py) | Discrete baseline, shared ROS subscriptions, feedback and fall checks |
| [stride](../scripts/stride.py), [qualification](../scripts/qualification.py) | Continuous references, startup checks, support evidence, timed push dispatch |
| [alignment](../scripts/alignment.py), [observations](../scripts/observations.py) | Timestamp pairing, force and moment balance, mass-weighted COM and contact hull |
| [campaign](../scripts/campaign), [archive](../scripts/archive.py), [replay](../scripts/replay.py), [plot](../scripts/plot.py) | Repeated fresh-world experiments, numeric extraction, verification and visualization |

## Experiment history

Cloud Linux amd64, retained image f9d2a2dedbd9, Ubuntu 22.04, ROS 2 Humble and Gazebo Fortress 6.18.0. All elapsed times below use simulation time. The [protocol commit](https://github.com/nlmehmet/humanoid-ros2-humble/commit/c8b9914) preceded tuning. Four development attempts missed instantaneous bilateral detection. The revised six-sample transfer check is explained in [lesson 13](lessons/13-continuous.md). Pilot 5 covered 1.76944 m. Pilots are excluded from qualification counts.

* [36ed6fb](../evidence/36ed6fb/summary.txt) passed three consecutive walks averaging 0.03508–0.03517 m/s across individual trials. Each routine sweep passed. One isolated 2.4 N s case stopped on ankle skew, two recovered. Three 3.2 N s trials missed recovery. [Transfer data](../evidence/36ed6fb/transfers.csv).
* [3960ffd](../evidence/3960ffd/summary.txt) searched buffered pairs and increased DDS depth to ten. One walk passed at 1.75688 m. Two stopped on freshness, one in calibration and one during the first step. At 100 Hz a ten-sample queue can exceed the 80 ms budget. This is a plausible delay mechanism. The logs do not isolate the exact callback cause.
* [2c1ac52](../evidence/2c1ac52/summary.txt) retained the bounded history search with DDS depth one. Walks one and three passed at 1.77032 and 1.75444 m. Walk two aborted on synchronization in step seven. This is the code merged in [PR #6](https://github.com/nlmehmet/humanoid-ros2-humble/pull/6).
* [ac166fe](../evidence/ac166fe/summary.txt) permits up to 20 simulated ms for bridge callbacks to supply a fresh pair before acquiring poses. The 10 ms pairing and 80 ms freshness limits are unchanged. The overall 360 wall-second watchdog bounds a stalled simulator. One walk passed at 1.77097 m. The second launch timed out waiting for the controller manager. Two Gazebo servers were alive concurrently. The batch was stopped without a second movement measurement.
* [43bce33](../evidence/43bce33/summary.txt) adds an isolated Gazebo partition and bounded process-group shutdown per launch. A new container ran with Docker init to reap exited processes. [Transfer data](../evidence/43bce33/transfers.csv).

Each batch used scripts/build followed by scripts/campaign in a separate built workspace or the retained lab. Every individual case launches a new Fortress process. Different launches exercise asynchronous scheduling on the same deterministic model. No terrain or parameter randomization was attempted.

## Reading the evidence

Each evidence directory is named by the tested source commit. summary.txt preserves exit codes, per-step extrema or pulse results and known errors. The gzip CSVs contain numeric observations and phase labels. The extra support table joins the walking interval by JointState time. One row of transfers.csv represents the end of a step observation window, about 0.29 s after the phase boundary. px and py are horizontal momentum in kg m/s. instant_samples counts individual bilateral ≥5 N readings after clearance. The actual online transfer gate integrates forces over six near-ground samples with at least one simultaneous paired contact. It does not require simultaneous instantaneous ≥5 N. Zero counts deserve inspection.

Slip is maximum horizontal sole-centre displacement relative to the stance anchor through transfer. A new anchor is set at the end of each landing window. This metric includes rocking and excludes part of initial touchdown. Small offsets can accumulate. Clearance uses the sole centre, not the lowest corner. Joint RMS compares all 20 measured positions to the nominal trajectory at observation time. Timing starts just after the bend and includes the final landing window. Height and tilt checks also cover calibration and the final hold.

Forces are inferred from ankle wrenches with foot weight and translational acceleration compensation. Matching allows 10 ms skew and an 80 ms wrench age bound. Empty or unmatched contacts contribute zero. Time differentiation uses the JointState clock with latest poses. Pose, IMU and force samples can have different latency. Rotational foot inertia is omitted. A small or negative vertical estimate during chatter is possible. Undefined geometry stays NaN. These estimates cannot validate hardware forces, ZMP control or a disturbance-stable walking policy.

## Walking results at 43bce33

Three consecutive fresh launches passed. All three alternated right and left for 20 swings without an intermediate settle command. All values are measured or reconstructed from simulation outputs. Distances in the table are world-frame quantities.

| Run | Time s | Travel m | Speed m/s | Least peak clearance mm | Max slip mm | Min advance mm | Min torso z m | Max tilt rad | Joint RMS rad |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 50.294 | 1.77022 | 0.035197 | 33.56 | 5.59 | 90.64 | 0.60994 | 0.00847 | 0.01033 |
| 2 | 50.297 | 1.76380 | 0.035068 | 33.77 | 5.23 | 90.60 | 0.60996 | 0.00889 | 0.01030 |
| 3 | 50.297 | 1.76827 | 0.035157 | 33.75 | 6.38 | 89.37 | 0.60996 | 0.00809 | 0.01034 |

![First isolated run showing knee tracking, COM progress, estimated vertical forces and tilt](continuous.png)

The neutral observer reported 106.045 N total compared with 10.82 × 9.81 = 106.1442 N expected, a difference under 0.1%. Static margin was 0.120 m. CoP radius and COM-to-capture offset at the end of calibration were below 0.001 mm. The nominal geometry and symmetry make this a basic consistency check.

Across 7,376 walking observations the maximum accepted contact skew was 10 ms. Every row had at least one pair. Replay independently found 60/60 qualifying unload and transfer windows. Only 43/60 transfers had an instantaneous bilateral ≥5 N sample after the last 20 mm clearance crossing (15, 14 and 14). The distinction matters when interpreting the force peaks.

The measured contact hull lacked sufficient area for a margin in 6,169 observations. CoP was undefined in six. As a separate comparison, take the nominal 240 × 140 mm axis-aligned rectangle centred on the stance sole when the opposite foot clears 20 mm and stance load exceeds 50 N. Across 1,176 such samples the COM and capture point were inside every time. Median COM margin was about 42 mm and capture margin about 51 mm. Estimated CoP fell outside in 919 samples, with per-run median signed margins from −1.70 to −0.27 mm. Edge loading, neglected rotation, changing foot orientation and sampling offsets limit this comparison. Do not use this pressure estimate as a certified contact measurement or as the sole stabilizing feedback.

Filtered forward COM velocity was positive in every walking sample. At the first 19 transfer endpoints of each run the inferred forward momentum ranged from 0.273 to 0.341 kg m/s. The model moves continuously, yet the nominal support comparison provides no evidence that forward momentum was necessary to avoid falling. The appropriate description is **slow continuous classical stepping with quasi-static characteristics**. Dynamic walking remains unproven.

## Disturbances at 43bce33

All nine disturbance launches started from upright double support with position control. The four routine pushes share a launch per sequence. High impulses use separate launches. The bridge requests one +x force pulse for one 1 ms physics step. Dispatch is scheduled relative to the calibrated clock, with a first delay of 0.5 s and routine spacing of 3 s. Maximum observed dispatch lateness was 19 ms. The exact simulator application instant and delivered impulse are not independently instrumented.

| Nominal impulse | Passes | Peak pitch excursion | Result |
|---|---:|---:|---|
| 0.2, 0.4, 0.8, 1.6 N s | 3/3 sequences | 0.00656–0.00694 rad at 1.6 | Remained within ±0.01 rad at the sampled times |
| 2.4 N s | 3/3 | 0.01707–0.01720 rad | Last re-entries 1.808, 1.779 and 1.997 s |
| 3.2 N s | 0/3 | 0.03244–0.03255 rad | Final pitch 0.02449–0.02494 rad at about 2.25 s |

The campaign exited 1 because all three 3.2 N s trials failed their recovery contract. The controller contained the routine impulses. Entry zero signifies no observed excursion outside the band. Bilateral load is checked at dispatch and at the final observation. See the [raw values](../evidence/43bce33/summary.txt). The isolated 2.4 N s cases avoid the history of the [original ascending sweep](gait-results.md), but a 3 ms deadline margin is shorter than a sampling interval. Timing, residual motion and contact switching are plausible sensitivities. This small sample cannot settle causality or guarantee recovery. Keep 1.6 N s as the routine tested bound. No walking pushes, lateral pushes or hardware tests were performed.

## Verification and scope

[PR #6 CI](https://github.com/nlmehmet/humanoid-ros2-humble/actions/runs/49137533205) passed at 2c1ac52. [Merged CI](https://github.com/nlmehmet/humanoid-ros2-humble/actions/runs/49138144402) passed at 3f1ec8b. A fresh source archive of 43bce33 in the retained Docker image passed the build, six deterministic tests, three continuous walks, three routine sweeps and three isolated 2.4 N s trials. Both complete three-walk datasets reproduced their transfer tables byte for byte in the image. No server remained after the campaign. The [release page](https://github.com/nlmehmet/humanoid-ros2-humble/releases/tag/v0.1.0) identifies the final revision and checks.

The [physical audit](gait-results.md) still applies. Boxes, unit friction, idealized position servos and a level floor limit interpretation. The effort controller is confined to a separate fixed rig. No hardware certification or learned controller is claimed. Local Gazebo and RViz rendering and owner-approved cleanup are separate. The owner retains the license decision.
