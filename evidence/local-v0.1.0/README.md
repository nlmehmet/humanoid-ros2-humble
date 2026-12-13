# Local graphical verification of v0.1.0

One local run completed **20 alternating steps** and advanced **1.77695 m** along world +x. The qualification process exited successfully and offline replay confirmed all 20 support transfers. This verifies the continuous simulation in a graphical environment. It does not establish repeatability on this host, dynamic balance, disturbance recovery or hardware performance.

## What was observed

The clean checkout at `2132c99cdb9d267054149d7a5cbd7036f5f20aa5` built with the sequential release script on Ubuntu 22.04 amd64 under WSL 2 and WSLg. ROS 2 Humble Desktop Full, Gazebo Fortress 6.18.0 and RViz 11.2.30 were used. All four control package builds matched the [release pins](../../Dockerfile).

Both the body controller and joint state broadcaster reported active. Gazebo displayed the upright model, knee bend and forward motion. RViz displayed the model and changing leg articulation with its torso frame fixed. The telemetry establishes the right-first sequence and final catch-up. Visual checks were sampled during the run. Owner sign-off remains separate.

## Results

Time runs from the last bend sample through the last walking sample, excluding the final hold. Speed uses simulation time. The comparison covers the [three cloud walks](../../docs/release.md) on the release simulator source.

| Measure | Local | Cloud range | Acceptance |
|---|---:|---:|---:|
| Duration (s) | 50.295 | 50.294–50.297 | descriptive |
| Torso travel (m) | 1.77695 | 1.76380–1.77022 | ≥ 0.60 |
| Mean speed (m/s) | 0.035331 | 0.035068–0.035197 | ≥ 0.030 |
| Joint tracking RMS (rad) | 0.010447 | 0.01030–0.01034 | ≤ 0.08 |
| Lowest peak clearance (mm) | 33.57 | 33.56–33.77 | > 20 |
| Largest stance slip (mm) | 5.74 | 5.23–6.38 | ≤ 10 |
| Smallest swing advance (mm) | 91.61 | 89.37–90.64 | ≥ 25 |
| Minimum torso height (m) | 0.60997 | 0.60994–0.60996 | ≥ 0.53 |
| Maximum tilt (rad) | 0.00704 | 0.00809–0.00889 | ≤ 0.15 |

Travel exceeded the longest cloud run by 6.73 mm. Tracking RMS was about 0.00011 rad above the cloud maximum. Both passed the original limits. One run cannot isolate the effect of rendering on timing.

![Torso travel and instantaneous joint tracking error over simulated time](motion.png)

![Peak swing height and opposite stance foot slip for each step](feet.png)

## Evidence and limitations

- [Trial](continuous-1.csv.gz) contains 2,734 samples across stand, bend, walk and hold. [Support](continuous-1-support.csv.gz) contains 2,504 rows matching the walking timestamps exactly. Time increased by 20–22 ms per sample. Maximum pairing skew was 10 ms. Every walking sample had at least one paired foot and positive filtered forward COM velocity.
- [Step summary](steps.csv) retains rounded measurements from the successful qualification output. Slip is the maximum horizontal displacement from the stance anchor. The initial anchors precede support recording, so the first slip and first two advances rely on the live measurements. Subsequent values agree with reconstruction to printed precision.
- Only the contact margin contains missing values. The hull had fewer than three vertices in 2,045 trial samples, including 2,043 walking samples. These remain `nan`. No continuous margin claim is possible. The estimated center of pressure was finite throughout but outside the nominal stance rectangle in 306 of 400 clear-swing samples. This approximation is unsuitable as proof of balance. See the [observer](../../scripts/observations.py).
- The two gzip streams contain the original CSV bytes with fixed headers, simulation times, numerical fields and phase labels. No wall-clock metadata, desktop images, machine paths or raw logs are included.

## Reproduce

Follow the [graphical handoff](../../docs/handoff.md) in a fresh checkout. The launch and test used the following commands after sourcing Humble and the built workspace in each terminal.

```bash
# Terminal A
export ROS_LOCALHOST_ONLY=1
ros2 launch joint_lab simulate.launch.py humanoid:=true sense:=true gui:=true

# Terminal B after startup
export ROS_LOCALHOST_ONLY=1
ros2 control list_controllers
timeout 360 python3 -u scripts/qualification.py continuous
```

For offline verification from the repository root, call the release replay function for this single trial. The standard command-line entry point expects three runs. The following prints the diagnostics and transfer rows without writing files.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=scripts python3 - <<'PY'
import csv, sys
from pathlib import Path
from replay import replay
replay(Path("evidence/local-v0.1.0"), "continuous-1", csv.writer(sys.stdout))
PY
```

SHA-256 of the decompressed files

```text
d14bc9860118d2fa194a70e0b81438674297ad8164dbf0b3ffff7a98252cdbdf  trial.csv
3872227b5d54a8412e806b0d9dac2ab92bf83e7c6cd87ef90b3888468b897b4d  support.csv
```

