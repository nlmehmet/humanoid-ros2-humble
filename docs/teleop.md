# Live keyboard and gamepad control

Drive the floating humanoid in one Gazebo Fortress world. The simulation stays
open through changes of direction, stops and loss of input. This is a slow,
level-ground exercise. There is no hardware mode.

## Start a session

Use a fresh Ubuntu 22.04 shell with [ROS 2 Humble and Fortress](handoff.md),
the [integrated walk's exported seed 27 actor](integrated.md) and no Python
virtual environment. The trained weights are local. From the repository root run

```bash
scripts/build
scripts/run_teleop "$PWD/ai-runs/gait27.npz" "$PWD/teleop-runs" gui
```

1. Wait for the controller checks, standing calibration and knee bend.
2. Open the printed address, normally [http://127.0.0.1:8765/](http://127.0.0.1:8765/),
   in **one** Edge or Chrome tab. If using WSL 2, run the command inside Linux and
   open the page in Windows through [localhost forwarding](https://learn.microsoft.com/en-us/windows/wsl/networking).
   The browser reads the devices. No Linux joystick device or additional input driver is required.
3. Keep the page focused beside Gazebo. Release the controls until it says
   **Ready for input**. Hold W briefly, then watch the transfer count and world X.
   RViz uses a torso-fixed frame. Use Gazebo or the panel to check travel.
4. Click **End simulation** for a controlled finish. Closing the tab alone
   requests a stop through loss of input. A session has a 15-minute wall-clock
   limit plus settling time. Ctrl+C aborts the run and tears down its processes.
   Closing Gazebo directly, pausing it or losing the sensor stream for 10 wall
   seconds aborts the trial and releases the session lock during teardown.

Use `headless` instead of `gui` for the same controls without simulator windows.
A fourth argument selects the loopback port. One live launcher per Linux user
can hold the lock. Run one ROS simulation at a time.

## Drive

| Motion in the robot's frame | Keyboard | Standard gamepad with LB / L1 held |
| --- | --- | --- |
| Forward / backward | W / S | Left stick up / down |
| Sidestep left / right | A / D | Left stick left / right |
| Turn left / right | Q / E | Right stick left / right |
| Stop after landing | Space, Stop button or release | Center sticks or release LB / L1 |

Press and release a button on the controller to make it visible to the browser.
Use the first [standard-mapped gamepad](https://www.w3.org/TR/gamepad/).
Button 4 enables motion. Axes 1, 0 and 2 are negated for forward, left and
counterclockwise yaw. A stick magnitude up to 0.2 on an axis gives zero.
Above it the dominant axis scales from 65% to 100% to keep swings measurable.
Keyboard directions override the pad. Opposites cancel. Ties favor forward/back,
then lateral motion. Diagonal and simultaneous turning commands are unsupported.

Each committed step takes 2.5 simulated seconds. A short press can commit a
whole opening and closing pair. Release stops new strides. The robot lands the
current foot and, if necessary, closes with the other foot. A change of axis
or sign uses the same return to double support. Hold the new direction through
the transition. Allow up to 5.5 **simulated** seconds after zero is accepted.
This can take longer in real time, especially with graphics.

The panel requests input updates every 50 ms. Space, focus loss and gamepad
removal disarm control. Silence for 350 ms of wall time also disarms it.
A stalled browser or a hidden tab can trigger the watchdog. To resume, focus
the panel and release all keys and LB / L1 first. A second tab cannot take
over an active session. Keep the service on loopback on a trusted computer.

## How it works

* [Browser input](../scripts/teleop.html) sends one JSON request at a time to
  the local [input handler](../scripts/live_input.py). The controller reads its
  latest bounded velocity directly. The limits are 0.036 m/s along body X,
  0.010 m/s along body Y and 0.024 rad/s about Z. These describe nominal
  full-stride motion. Acceleration, closure and slip affect measured speeds.
* The [planner](../scripts/live_gait.py) picks the next swing from the latest
  command at the support boundary. Longitudinal strides can chain. Side steps
  open outward and close. Turns change foot yaw in pairs. The backward landing
  target extends by at most 0.35 mm during double support and returns to level.
* The [ROS node](../scripts/teleop.py) sends joint trajectories to the isolated
  body controller, with the integrated IMU feedback and a fading ankle residual.
  It never sets the base pose. Joint timestamps drive gait phase. Gazebo poses
  provide the displayed world coordinates and heading.
* A failed calibration, synchronization, fall, tracking, slip, directed swing or
  transfer check aborts the experiment. See the [test protocol](teleop-protocol.md).
  The observer can produce missing support margins or negative load estimates.
  A passed transfer is evidence for this simulation only.

## Reproduce the checks

```bash
python3 scripts/check_teleop.py -v
scripts/run_teleop "$PWD/ai-runs/gait27.npz" "$PWD/teleop-runs" headless
```

For the end-to-end check, leave that terminal open. In a second terminal with
Node.js and Playwright, from the repository root, run the browser test against
the default port. No other control tab should be open. The optional installation
below keeps test dependencies out of the checkout's tracked files.

```bash
npm install --prefix build/browser playwright@1.62.1
build/browser/node_modules/.bin/playwright install chromium
NODE_PATH="$PWD/build/browser/node_modules" node scripts/check_teleop.cjs
```

On Windows with Playwright already available to Node and Edge installed,
use PowerShell from a checkout of the same revision.

```powershell
$env:BROWSER_CHANNEL = "msedge"
node scripts/check_teleop.cjs
```

The test drives the real page with browser key events and substitutes
standard gamepad samples for `navigator.getGamepads()`. It checks measured
motion, transfer counts, stop reasons, settling delay, drift and a live reversal.
The missing-packet case interrupts HTTP traffic for 650 ms. A successful run
ends the simulation. If an assertion fails, reopen the page and end the run.
The CSV files are buffered in memory (up to 64 MiB) and flush on exit.
A forced kill can lose samples. Use the page for live feedback.
Inspect `commands.csv` for the applied input, phase, transfer count and world
pose. See `teleop.log` for each swing and `trial.csv`, `support.csv` and
`motion.csv` for the sensed trial. Keep these files and weights out of Git.

[Measured results](teleop-results.md) · [Lesson on stopping](lessons/17-live-control.md)
