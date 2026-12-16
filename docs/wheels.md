# Wheeled humanoid

The 1.15 m tall robot has a cylindrical body, two articulated cylindrical arms and a spherical head. Two powered wheels carry the robot on a flat floor. The orange chest light faces forward. Both elbows start at 90°.

## On this Windows computer

1. Double-click **Wheeled Robot - Gazebo** on the desktop or **Start-Wheels.cmd**. Keep the console open. Wait for the robot and the panel address.
2. **Click the 3D view in Gazebo**, release any held keys and hold **W** or **↑** for forward. Hold **S** or **↓** for reverse. Release to brake. The key guide lights up as you drive. **Space** brakes and resets the head and arms. To resume, release all keys first.
3. To use the browser instead, click the control page. The same keys work there. Select **Forward and back** for the automatic demonstration. Keep the tab focused until the robot stops. **Greet** raises the right arm, **Rest** lowers both arms and **90°** restores the starting pose.
4. Changing windows brakes the robot. Click back into the window where you want to drive. If the panel is missing, double-click the shortcut again or open the address printed in the console. The panel uses port 8766 or 8767. Reload an older tab after restarting the simulation.
5. Select **End simulation** on the panel to close the run. A new run starts with the robot at the origin. Each session lasts up to 30 minutes.

| Action | Keyboard or panel | Standard gamepad |
|---|---|---|
| Forward or reverse | W / S or ↑ / ↓ | Left stick forward or back |
| Turn in place | A / D, Q / E or ← / → | Right stick left or right |
| Steer through a curve | Hold drive and turn together, or use a Curve button | Use both sticks together |
| Brake | Release the drive controls | Release LB / L1 |
| Brake, center the head and return the elbows to 90° | Space or Stop | Use the panel |
| Move head and arms | Select a Head or Arms pose | Use the panel |

Hold **LB / L1** to enable gamepad input. Keyboard commands take precedence. Release all inputs after changing focus or reconnecting. The robot turns to change direction and cannot move directly sideways. Greet holds a raised arm. Reach is a pose with no grasping or object detection.

The browser follows the robot and shows its measured joint positions. Drag to orbit, scroll to zoom and use Reset view to face the robot. In Gazebo, scroll toward the robot if it looks small. Position and heading come from Gazebo's world pose. Wheel speeds are in radians per second. A missing input stream triggers braking after 0.35 seconds of wall time. Stopping takes additional time and distance.

## Other launch options

In a Windows terminal in the launcher folder, run `.\Start-Wheels.cmd headless` for the same simulated robot with the browser view alone. Use `.\Start-Wheels.cmd rviz` to add RViz. The default launcher opens Gazebo and the panel. The browser preview uses WebGL 2. If unavailable, use the native Gazebo window.

The installed project is in the **Humanoid-v010** WSL distribution under **/home/robot/robotics/wheeled-humanoid**, branch **feature/wheeled-humanoid**. The launcher targets that installation. The original walking project, weights and launchers remain separate. The wheel mode needs no trained walking policy and sends no physical robot commands.

## Rebuild a copy

The archive includes the ROS package, controls, tests, lessons and reference data. Use an empty directory on the Linux filesystem inside an existing Ubuntu 22.04 environment with ROS 2 Humble, Gazebo Fortress, colcon and the packages listed in `src/joint_lab/package.xml`. The native keyboard plugin also uses the Fortress development packages `libignition-gui6-dev`, `libignition-transport11-dev`, `libignition-plugin-dev`, Qt 5 development tools and `pkg-config`. Without the Fortress development files, the build falls back to the browser controls. Run the following in Bash from the extracted project root. If a Windows extractor removed executable bits, use the Bash invocations below.

```bash
bash scripts/build
source install/setup.bash
python3 scripts/check_wheels.py
bash scripts/run_wheels headless
```

To show Gazebo instead, end the current run and use `bash scripts/run_wheels gui`. To test a second copy, start it only after stopping the first. The launcher isolates the ROS domain and Gazebo partition. Each run creates `wheel-runs/<run>/` with controller logs, world pose, wheel rates and joint data. Run the scripts from the extracted directory when testing a copy since the Windows launcher always uses the installed path.

## What changed

- [Humanoid Xacro](../src/joint_lab/urdf/humanoid.urdf.xacro) keeps walking as its default. The [wheeled model](../src/joint_lab/urdf/rolling_base.xacro) uses 0.10 m radius wheels spaced 0.46 m apart and low-friction spherical contacts to approximate ball casters. The [round body](../src/joint_lab/urdf/cylindrical.xacro) has a 0.36 m diameter torso, a 0.29 m diameter head and cylindrical arm segments on either side. Collision and inertia calculations use the principal solids. Thin trim is visual only. The earlier wheeled geometry can still be generated with the Xacro arguments `wheels:=true cylindrical:=false`.
- [Control parameters](../src/joint_lab/config/wheels.yaml) limit forward speed to 0.42 m/s and turning speed to 1.2 rad/s. The [Humble differential drive controller](https://control.ros.org/humble/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html) receives body velocity on `/drive/cmd_vel_unstamped`. It publishes wheel odometry on `/drive/odom`. An independent trajectory controller moves the eight upper joints. Gazebo uses [gz_ros2_control](https://control.ros.org/humble/doc/gz_ros2_control/doc/index.html).
- The [browser panel](../scripts/wheels.html) renders the same URDF with a bundled copy of [Three.js](../scripts/vendor/three-LICENSE.txt). The [driver](../scripts/wheels.py) reads joint feedback and world pose. It never sets the simulated robot's pose directly.
- [Steering lesson](lessons/18-wheels.md) · [Validation protocol](wheels-protocol.md) · [GUI measurements](../evidence/wheels/gui.json) · [Clean build measurements](../evidence/wheels/headless.json)

## Driving from the Gazebo window

The [GUI plugin](../src/joint_lab/gui/WheelKeys.cc) handles press and release events in the main Gazebo window. It clears held directions on focus loss. Every 50 ms the plugin publishes a direction mask in the current Gazebo partition. A one-way bridge forwards `/wheels/intent` to the driver. The driver shares speed limits and braking logic with the browser. Background tabs can read feedback without reserving the controls. The plugin uses the [Fortress GUI plugin interface](https://github.com/gazebosim/gz-gui/blob/ign-gui6/src/plugins/key_publisher/KeyPublisher.cc).

Local Ubuntu 22.04 WSL checks for `9e2e2c4` used `bash scripts/build`, `source install/setup.bash`, `python3 scripts/check_wheels.py` (14 passed) and `python3 scripts/check_teleop.py` (8 passed). The isolated GUI trial used the same source with a separate lock, log directory and panel port. The desktop launcher then started the installed GUI and confirmed forward motion, reverse and steering.

In the GUI trial, an X11 test sent key events only to the focused Gazebo window. Hold ↑ for 1.15 s, release, wait for rest, then hold ↓ for 1.15 s and press Space before releasing ↓. Distance is measured from Gazebo world positions. Braking time ends when both wheel rates are below 0.02 rad/s.

| Native input | Travel | Braking time in simulation |
|---|---:|---:|
| ↑ then release | 0.507 m forward | 0.540 s |
| ↓ then Space | 0.444 m backward | 0.548 s |

The native trial ended with code 0. The Windows launcher also ran a fresh headless server with automatic browser opening suppressed. The Chrome test `node scripts/check_wheels.cjs` passed, including manual drive, the timed demo, release, Space, focus loss, simulated gamepad input and network interruption. The demo traveled 0.991 m forward and 0.961 m backward. The launcher returned code 0.

## Cylindrical robot test

On revision `44468ed`, the Windows launcher started Gazebo Fortress in the existing local WSL environment. The Chrome test selected **Forward and back**, then checked manual driving, the 90° pose, arm and head movement, steering, braking and loss of input. Both runs ended cleanly.

| Demo measurement | [Graphical run](../evidence/wheels/cylinder-gui.json) | [Headless run](../evidence/wheels/cylinder-headless.json) |
|---|---:|---:|
| Forward | 0.978 m | 0.942 m |
| Backward | 0.964 m | 0.958 m |
| Distance from start after braking | 1.34 cm | 1.51 cm |

The demo uses timed velocity commands against the simulation clock. Input timing affects the return distance. The [recorded samples](../evidence/wheels/straight-run.csv) are from the headless run. The preview video replays its measured world position and joint angles. All 32 Python checks across the five suites passed, as did 361 leg round trips and four rejection cases. The walking URDF matched the previous expansion. The gamepad input was simulated.

Run `python3 scripts/check_wheels.py` after building and sourcing the project. For the complete drive sequence, run `node scripts/check_wheels.cjs` against a fresh panel as described below. Use `PANEL_URL` if the server printed an alternate address. The default browser launch was suppressed during these automated checks.

## Earlier elbow update

The arm command uses −π/2 rad at each forearm joint and zero shoulder rotation. The sign follows the model's +Y elbow axes. At revision `6984f3d`, the headless Gazebo and Chrome test measured both bends within 0.01° of 90° at startup, during forward drive and after a Space reset from Rest. The updated browser test also checks reselecting 90° after Greet. All nine wheel checks and eight teleoperation checks passed. See [measurements](../evidence/wheels/elbows.json).

If the printed address uses port 8767, set `PANEL_URL` to that address before running the browser test.

## Earlier local validation

The tested simulation revision was `acbf4a8` on Ubuntu 22.04.5 under WSL, with Gazebo Sim 6.18.0, gz_ros2_control 0.7.21 and diff_drive_controller 2.54.1. The Windows launcher started the native GUI. The automated test opened Chrome directly with automatic tab opening suppressed. A separate build from a clean source archive ran the same browser test against a headless server. Both sessions exited with code 0.

| Measured in the test sequence | Gazebo GUI | Clean headless build |
|---|---:|---:|
| Forward travel to reversal peak | 0.507 m | 0.519 m |
| Reverse travel when the check completed | 0.276 m | 0.280 m |
| Left / right pivot angle | +0.858 / −0.906 rad | +0.875 / −0.901 rad |
| Longest brake time from a zero command | 0.580 s | 0.572 s |
| Brake time from packet timeout | 0.532 s | 0.528 s |
| Travel during interrupted requests | 0.260 m | 0.258 m |

Each run exercised key release, two pivots, Space, focus loss, pointer release, simulated gamepad enable release and missing browser requests. The interruption lasted 1.1 wall seconds. Brake timing uses simulated seconds and a wheel speed threshold of 0.02 rad/s. The packet-loss timing was read directly from the driver CSV during the browser outage. These are sample results, not stopping guarantees.

To reproduce the browser run, start a fresh server without opening another panel. Run `node scripts/check_wheels.cjs` with Playwright available and set `BROWSER_CHANNEL=chrome` for installed Chrome, or use Playwright's bundled Chromium. The script stops the session on success. The tester uses synthetic gamepad samples.

The five Python suites passed 29 checks. The leg solver passed 361 round trips and four rejection cases, and both archived walking transfer tables reproduced exactly. The walking model matched the original expansion except for its source-path comment. No new full walking simulation, physical gamepad, RViz mode, cloud CI, slope or hardware test was performed. The first browser harness had an extra JavaScript invocation that stopped the test at startup. It was fixed before the measured runs. The first floor was dark, so the final dedicated world uses a lit gray surface.
