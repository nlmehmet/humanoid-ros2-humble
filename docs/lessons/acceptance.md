# Pre-run contract

Use position control for a fixed-base swing link. Check zero hold, +0.5, −0.5 and return to zero within ±1 rad. A two-second linear segment requests at most 0.5 rad/s, below the 2 rad/s limit. Require an intermediate sample in the central 40% of every move. Allow 0.01 rad absolute error (about 3 mm at 300 mm radius) for 0.2 s of continuous feedback with no gap over 50 ms. The dwell spans 10% of a segment to reject transient crossings. Allow one extra second beyond the commanded duration for tracking and discovery jitter. Measure settling from the last pre-command JointState timestamp to the first sample of the qualifying interval. Report endpoint error separately. Reject stale feedback and limit excursions. These are educational simulation criteria.

## 2026-12-13 cloud results

From main dfc8927 plus the accompanying joint_lab sources, scripts/validate exited 0 on the retained Humble image. One package built. Both controllers were active. Values are simulated radians and seconds, rounded for display.

| Command | Intermediate | Endpoint | Absolute endpoint error | Settling |
| ---: | ---: | ---: | ---: | ---: |
| 0 | hold | 0 | 0 | 0.001 |
| +0.5 | +0.25 | +0.5 | 3.768e-11 | 1.975 |
| −0.5 | 0.00 | −0.5 | 1.035e-11 | 1.993 |
| 0 | −0.25 | 0 | 3.370e-11 | 1.973 |

The very small final errors characterize an ideal position interface. The test does not measure actuator torque or hardware precision.
