# Fortress experiment record · 2026-12-13

Baseline cf3cd564119bd38e23a144792d76b8447b8c5c67. Cloud Linux amd64, retained image f9d2a2dedbd9, Humble and Fortress 6.18.0. The source snapshots below identify the implementations used in the working tree. The gait run preceded the documentation commit. All timings use simulated seconds.

## Reproduce

Use the image from `scripts/install` or the retained image. From the repository root run `scripts/validate` for all routine checks. To capture a separate trace, use a writable container workspace. These commands stream a copy of the source, then export the result without bind-mounting private checkout files.

```bash
set -eo pipefail
tar cf - scripts src | docker run --rm -i --network none humanoid-ros2-humble:dev timeout 420 bash -ec '
mkdir /lab
cd /lab
tar xf -
scripts/build >&2
scripts/test gait >&2
cat gait.csv' > gait.csv
python3 scripts/plot.py gait.csv gait.png
```

## Ten alternating landings

The measured run used the gait code in 4b63e4cafe4956ee19975ae80a1e9b2aaa409567. Both scripts/build and scripts/test gait exited 0. A fresh startup and a single simulation produced 3,302 sampled rows over 67.70 s including preparation. Five right and five left swings alternated. Torso travel was 0.392440 m, minimum torso z 0.609989 m, maximum sampled roll/pitch norm 0.001108 rad, and all-joint RMS error 0.008434 rad. Maximum planar displacement from the start of a stance phase was 1.728 mm. This is a phase-relative sole-centre metric. Foot rocking contributes and offsets can accumulate across phases.

| Step | Swing | Peak sole-centre height (mm) | Opposite foot displacement (mm) |
| ---: | --- | ---: | ---: |
| 1 | R | 26.54 | 0.296 |
| 2 | L | 26.17 | 0.375 |
| 3 | R | 26.29 | 0.322 |
| 4 | L | 26.17 | 0.397 |
| 5 | R | 26.36 | 0.299 |
| 6 | L | 26.37 | 0.384 |
| 7 | R | 26.45 | 0.345 |
| 8 | L | 26.49 | 0.377 |
| 9 | R | 26.38 | 0.370 |
| 10 | L | 26.25 | 0.391 |

[Pre-run targets](gait-contract.md) were retained as pass thresholds. The final plan uses 75 mm lateral transfer and a 40 mm reference arch. An early 80 mm transfer left the nominal landing foot nearly unloaded. A 55 mm experiment failed its bilateral load check. Another run exposed alternating low loads at re-centering. The final controller uses a 150 ms command horizon and confirms three consecutive bilateral readings ≥5 N after re-centering. Each step includes a transfer, swing and deliberate settling. This demonstrates quasi-static stepping. Sustained dynamic walking remains open.

![Joint, COM, load and attitude traces](gait.png)

## Physical audit and limitations

* Uniform boxes for 21 links total 10.82 kg. The static COM was at z = 0.64804 m. The test recomputes the three principal inertias and checks all 20 limits. At neutral the specified knee and elbow ranges terminate at zero. Hip, shoulder, neck and ankle bounds of ±1 rad are educational approximations. The knee range is 0 to 2 rad and elbow range −2 to 0 rad.
* Identical nominal 20 N m and 3 rad/s bounds, 0.1 N m s/rad damping and ideal position actuation simplify the hardware. Commanded tracking does not establish motor feasibility. The separate anchored effort trial in 4b63e4c passed +0.25, −0.25 and zero rad with maximum final-window errors 0.00007425, 0.00007426 and 4.92e−9 rad. Run scripts/test effort in the built container.
* SDF inspection confirmed sole friction parameters μ = μ₂ = 1. Floor settings match. Actual friction, impact compliance, sensor noise, self-collision and backlash need calibration. At rest we estimated 53.02 N per foot versus total expected 106.14 N. Static CoP was near the origin.
* During impacts the vertical estimates ranged from −7.64 to 306.41 N across feet. A negative normal load is nonphysical. The signed COM margin briefly reached −0.128 m. Sparse contacts, link acceleration and asynchronous wrench estimates limit interpretation. The hull and CoP are diagnostics. Balance control uses the IMU and simulator-derived COM velocity.
* [Impulse tests](lessons/11-recovery.md) include a failed 3.2 N s stress trial at b667f1f362ba8b9446cb5a2b61c7933e6da17ebd. [GUI instructions](lessons/12-visualization.md) require local verification.
