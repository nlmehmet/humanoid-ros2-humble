# Mobility and supine recovery

Cloud MuJoCo experiment on Debian 13 at 8aaaa72ea2ce29505bc85e7477281e650838f6f1. Follow the [setup and measurement notes](13-whole-body.md). Run both commands from the checkout root.

```sh
python scripts/physics.py
python scripts/physics.py --flex
```

The [original model](../../evidence/mobility/stock.txt) exits 1 with 13/14. The [experimental model](../../evidence/mobility/flex.txt) exits 0 with 14/14. Each full suite ran twice with identical printed results for that configuration. These are deterministic repeats from the same starting states. The leg solver also passed 361 round trips and four rejection cases.

| Measure | Previous | Both new configurations |
|---|---:|---:|
| Run travel, 4 s command | 0.516 m | 0.776 m |
| Running flight intervals at least 40 ms | 5 | 9 |
| Hop clearance, lower of both feet | 3.75 mm | 6.70 mm |
| Dynamic travel, 9 s command | 0.918 m | 1.307 m |

Travel includes the final one-second observation. Running gained speed with a longer swing and more vertical movement. Lateral drift increased from 7 to 44 mm. The hop uses a deeper preload and later knee flexion during landing. Dynamic mode increases horizontal reach and reduces swing height. The expected foot supported all 12 mid-swing samples. This is an open-loop gait on a known surface. No human-likeness or disturbance robustness test was performed.

## Why two models?

With the original joint ranges the arm brace now brings the torso within 12.39 degrees of vertical. The pelvis stays at 0.116 m, so the standing check still fails. This does not establish that recovery is impossible.

The optional flag changes the in-memory model before compilation and selects a separate optimized recovery sequence. The repository URDF stays unchanged. Both sides use these ranges in radians.

| Joint | Original | Experimental |
|---|---|---|
| Hip pitch | −1 to 1 | −2.45 to 1 |
| Knee | 0 to 2 | 0 to 2.75 |
| Ankle pitch | −1 to 1 | −1.4 to 1 |

The experimental controller brings the trunk up, draws in the legs and extends them. Starting on its back, the free body reached a final height of 0.609 m and tilt of 0.14 degrees. The last three seconds met the upright and height checks. Peak joint speed was 2.90 rad/s. Neither mode detects a fall or handles arbitrary starting orientations.

**Geometry limitation.** Robot self-contact is disabled in both simulations. A separate 100 Hz MuJoCo geometry-distance check during experimental recovery found overlapping simplified boxes, including up to 60 mm at the torso and thigh and about 3 mm between thigh and foot. The result only passes the stated simulation criteria. The geometry needs redesign and collision-enabled testing before drawing physical conclusions. No hardware, Gazebo or GUI verification was performed.
