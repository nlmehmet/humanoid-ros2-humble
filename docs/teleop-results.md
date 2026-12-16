# Fortress live control checks

The [protocol](teleop-protocol.md) was set before testing. Tests ran locally
on Ubuntu 22.04 under WSL 2 with ROS 2 Humble, Gazebo Fortress 6.18.0 and
the integrated seed 27 actor. A Windows Edge browser connected through
loopback. Keyboard events came from Playwright. Standard gamepad samples
were synthetic. No physical controller or physical robot was tested.

## Regression checks

A clean checkout of `1b4c3c3` built with `scripts/build`. The following commands
passed. The four test scripts ran 6, 4, 3 and 8 tests respectively. The leg
check completed 361 round trips and rejected four invalid inputs. Both
archived transfer tables matched exactly.

```bash
source install/setup.bash
python3 scripts/check_geometry.py
python3 scripts/check_wrenches.py
python3 scripts/check_actor.py
python3 scripts/check_teleop.py
python3 scripts/leg.py
for table in evidence/*/transfers.csv; do
    python3 scripts/replay.py "$(dirname "$table")" build/replayed.csv
    diff -q build/replayed.csv "$table"
done
```

The shared helper refactor at `e018922` matched all 14 original motion
references at 1,001 times per motion against `e8861fd`. The comparison caught
a missing argument in the running reference during development. It was fixed
before the comparison passed. A fresh fixed regression using the same source
tree completed 20 transfers over 1.76771 m in 50.296 simulated seconds.
Tracking RMS was 0.01149 rad. The launcher's offline replay of the
same recording verified all 20 transfers.

```bash
scripts/run_integrated "$PWD/ai-runs/gait27.npz" "$PWD/integrated-runs" headless
```

## Development runs

The keyboard pilot completed 12 transfers in one world. A second world
completed the mixed 30-transfer sequence, including a 0.18443 m return
during the live reversal. Both used work in progress on top of `e018922`.
The mixed pilot had an unexpected timeout during W. The robot closed its
stance. The exact cause was undetermined. The revised test checks the cause
of every stop, waits for a ready browser and intercepts requests only during
the deliberate outage. The controller also previews the next step across
the 80 ms look-ahead boundary. The watchdog and all transfer limits remain
unchanged.

Measured motion in the mixed pilot, projected onto the initial heading of
each segment. The last two rows use radians. The time to hold ranged from
3.913 to 5.098 simulated seconds after zero. Maximum horizontal drift over
the following half-second checks was 0.577 mm. Maximum measured stance slip
was 4.61 mm.

| Command | Keyboard | Synthetic gamepad |
| --- | ---: | ---: |
| Forward (m) | +0.09452 | +0.09271 |
| Backward (m) | −0.09360 | −0.09300 |
| Left (m) | +0.05031 | +0.05126 |
| Right (m) | −0.05057 | −0.05128 |
| Left turn (rad) | +0.13152 | +0.12999 |
| Right turn (rad) | −0.13478 | −0.13123 |

See [the reproduction instructions](teleop.md#reproduce-the-checks) for
the full browser sequence. The latest end-to-end result is recorded on the
pull request. A visual inspection of the control page or a synthetic
disconnect cannot establish hardware compatibility.

## Loss of simulator time

Closing a graphical development world directly left the original live node
waiting for joint timestamps. The new steady-clock timer aborts a trial after
10 wall seconds without a complete sensor tick. In a separate domain without
a simulator the node raised the expected timeout and exited with code 1 in
12 seconds including startup. This test covers a missing stream. Use the
panel's **End simulation** button for an orderly stop.

Run from the repository root after building. Choose an unused ROS domain.
The outer timeout must not fire.

```bash
source install/setup.bash
root=$PWD
(
    cd "$(mktemp -d "$root/build/stall-XXXXXX")" || exit 1
    export ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=98 ROS_LOG_DIR="$PWD/ros"
    export IGN_PARTITION="no-world-$$" GZ_PARTITION="no-world-$$"
    rc=0
    timeout 18 python3 -u "$root/scripts/teleop.py" "$root/ai-runs/gait27.npz" >stall.log 2>&1 || rc=$?
    test "$rc" -eq 1 && grep -F 'TimeoutError: No complete sensor tick' stall.log
)
```

## Follow-up on the live transition window

The stricter browser test at `829ffb2` rejected a stop that preceded W release.
A diagnostic trace showed a browser request timeout during startup. A later
forward landing in the same session failed the bilateral load check. Inspection
showed that the live loop had stopped observing opening steps at the nominal
boundary, 290 ms before the fixed trial would have stopped observing.

The follow-up uses the full fixed-trial observation window on every step while
continuing the next trajectory. The browser test allows three seconds for a
new browser process to start. The loopback socket has a separate idle timeout.
The 350 ms command watchdog, six-sample landing window, load thresholds,
direction, slip and tracking checks are unchanged.

## Buffered run on the PR

At `26323dc` the first 24 transfers passed. During the next swing a gap of
0.742 simulated seconds between control samples preceded a missed load window.
The trial aborted. Host I/O pressure was high. That observation alone does
not establish a cause. The follow-up buffers the four CSV streams to reduce
blocking writes during motion. No acceptance bound changed.

The following headless test used the buffered controller in this change on
top of `26323dc`. From Windows, Edge 159 and Playwright 1.62.1 drove the
[full sequence](teleop.md#reproduce-the-checks). Both the browser test and
the launcher exited successfully. One world, 30 checked transfers. The first
12 used keyboard events and the next 12 used synthetic gamepad inputs.
Values are signed base travel in the initial frame of each segment or change
in yaw. Times are from the accepted zero command to the first browser-observed
hold in simulated seconds.

| Direction | Keyboard | Time (s) | Gamepad | Time (s) |
| --- | ---: | ---: | ---: | ---: |
| Forward (m) | +0.09525 | 4.141 | +0.09403 | 4.093 |
| Backward (m) | −0.09279 | 4.156 | −0.09282 | 4.108 |
| Left (m) | +0.05034 | 3.920 | +0.05052 | 4.095 |
| Right (m) | −0.05149 | 4.146 | −0.05208 | 4.177 |
| Left turn (rad) | +0.13275 | 4.087 | +0.13021 | 4.115 |
| Right turn (rad) | −0.13287 | 4.154 | −0.13286 | 4.174 |

Space stopped S, interrupted HTTP traffic stopped A, a blur event stopped D
and removing the pad during its left turn disarmed it. The other segments
stopped on key or enable release. Deflected sticks without enable produced
no stride. During the last six transfers a W to S change while walking
produced +0.18832 m and then −0.18532 m. The final release took 4.965 s
to reach hold. The largest horizontal drift measured by the browser over
the next half second was 0.52 mm.

The largest sample interval was 25 ms. Peak stance slip was 6.29 mm,
minimum peak swing clearance was 34.04 mm and the largest per-step tracking
RMS was 0.01187 rad. Maximum tilt was 0.01052 rad, minimum root height
was 0.60997 m. Scheduling stalls or missing force pairs can still abort a
trial. These measurements describe this level-ground run, without a hard
real-time guarantee.
