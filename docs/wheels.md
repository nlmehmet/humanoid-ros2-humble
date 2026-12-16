# Wheeled humanoid

The original humanoid now has a second locomotion option. It keeps the 1.15 m standing height, torso, two neck joints, both shoulders and both elbows. The 12 leg joints are replaced by a fixed mast, two driven wheels and two passive supports. The orange strip marks the front. This is an indoor, flat-floor simulation.

## On this Windows computer

1. Double-click **Start-Wheels.cmd**. Leave the console open while driving. Gazebo and the browser panel start in the same session. If the browser does not appear, wait for the launcher to print **Open** and use the address on that line. The panel uses port 8766 or falls back to 8767 when 8766 is busy.
2. Click the control page and release any held inputs. Hold **W** briefly, release, then hold **A**. Compare the two wheel speeds during each move. Both elbows start at 90° with the forearms pointing forward. Click **Greet** to raise the right arm, **Rest** to lower both arms or **90°** to restore the starting pose.
3. Use **End simulation** to stop the robot and close the run. Each launch starts a fresh simulation. Only one control tab can drive. The session ends automatically after 30 minutes.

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

The archive includes the ROS package, controls, tests, lessons and reference data. Use an empty directory on the Linux filesystem inside an existing Ubuntu 22.04 environment with ROS 2 Humble, Gazebo Fortress, colcon and the packages listed in `src/joint_lab/package.xml`. Run the following in Bash from the extracted project root. If a Windows extractor removed executable bits, use the Bash invocations below.

```bash
bash scripts/build
source install/setup.bash
python3 scripts/check_wheels.py
bash scripts/run_wheels headless
```

To show Gazebo instead, end the current run and use `bash scripts/run_wheels gui`. To test a second copy, start it only after stopping the first. The launcher isolates the ROS domain and Gazebo partition. Each run creates `wheel-runs/<run>/` with controller logs, world pose, wheel rates and joint data. Run the scripts from the extracted directory when testing a copy since the Windows launcher always uses the installed path.

## What changed

- [Humanoid Xacro](../src/joint_lab/urdf/humanoid.urdf.xacro) keeps walking as its default. The [wheel option](../src/joint_lab/urdf/rolling_base.xacro) adds a 0.50 × 0.38 m chassis, wheels of radius 0.10 m at 0.46 m separation, and low-friction spherical contacts that approximate ball casters.
- [Control parameters](../src/joint_lab/config/wheels.yaml) limit forward speed to 0.42 m/s and turning speed to 1.2 rad/s. The [Humble differential drive controller](https://control.ros.org/humble/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html) receives body velocity on `/drive/cmd_vel_unstamped`. It publishes wheel odometry on `/drive/odom`. An independent trajectory controller moves the eight upper joints. Gazebo uses [gz_ros2_control](https://control.ros.org/humble/doc/gz_ros2_control/doc/index.html).
- The [browser panel](../scripts/wheels.html) renders the same URDF with a bundled copy of [Three.js](../scripts/vendor/three-LICENSE.txt). The [driver](../scripts/wheels.py) reads joint feedback and world pose. It never sets the simulated robot's pose directly.
- [Steering lesson](lessons/18-wheels.md) · [Validation protocol](wheels-protocol.md) · [GUI measurements](../evidence/wheels/gui.json) · [Clean build measurements](../evidence/wheels/headless.json)

## Elbow update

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
