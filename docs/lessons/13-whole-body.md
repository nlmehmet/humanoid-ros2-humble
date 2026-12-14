# Whole-body motion experiments

[Recorded output](../../evidence/whole-body/results.txt) for ce430df4484e2b8ea6950a981e865e4ee6f7d146. The original Gazebo continuous test still selects the original arm posture. On the Humble build, use `scripts/test wholebody` to request the new forward gait under the original Gazebo qualification gates. This path awaits Gazebo validation. The other modes run through the experimental simulator only.

## Reproduce the headless experiments

From the checkout root in an isolated Python environment on Linux, run

```sh
python -m pip install mujoco==4.1.0 xacro==2.2.0 numpy==2.3.5
python scripts/leg.py
python scripts/physics.py forward backward left right turn90 turn180 squat wave stairs uneven run jump dynamic
python scripts/physics.py recover
```

No arguments runs every case. The suite exits nonzero if any case fails. Recovery currently fails. Each case starts independently, with one second of settling before motion and one second of observation afterward. No chaining, hardware or GUI validation. A frozen scenario with a known floor profile is much easier than navigating unseen terrain.

## Reading the results

The free torso moves only through gravity and joint/contact dynamics. MuJoCo imports the box geometries and inertias from the existing Xacro. Separate servo assumptions include position gains 1500 and 17, armature 0.025, a 20 N m cap and a 1 ms step. Self-contact is disabled. Joint targets are slew limited to 2.6 rad/s (2.3 for running). The final test rejects measured joint speeds above 3 rad/s during the active and observation periods. This setup does not reproduce the Gazebo bridge or its IMU corrections.

X, Y and Z describe the final torso origin in metres. Heading is unwrapped. L, R and Air count intervals of at least four consecutive 100 Hz samples with left-only, right-only or neither foot touching. They can include repeated losses of contact within one step. They are not step counts. Air is meaningful only for upright trials. Inspect the mid-swing checks for alternating support. Each OK requires the final upright hold, both feet touching at the end, the speed check and the mode-specific tests in physics.py. This is one deterministic run per case, with no disturbance or robustness claim.

Shoulder pitch follows the opposite leg. Elbow flexion varies with swing. Neck yaw cycles once per stride and pitch once per step. The test compares measured joint motion against the gait phase and checks opposite shoulder motion. Wave uses both arms because the robot has no wrist joints. No visual naturalness rating was made.

The stairs are two 25 mm rises with 270 mm treads. The uneven path uses successive heights of 12, 4 and 18 mm. The run is a short shuffle with brief flight. The jump is a small hop. An earlier unrestricted jump exceeded 14 rad/s and is unsuitable. Dynamic mode reports when the horizontal center of mass falls beyond the projected stance sole during single support. Its brief excursions do not establish human-like gait, feedback recovery or sustained dynamic stability.

The supine tuck and brace trial cannot bring the torso over the feet. Tests varying elbow extension, hip tuck and knee flexion also failed. Next investigate a staged side roll and kneeling transition with self-contact and measured support before attempting extension. Never command these simulation references on hardware.
