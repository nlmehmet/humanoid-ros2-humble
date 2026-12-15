# Integrated humanoid walk

This simulation uses the v0.1.0 ROS 2 walk and its step checks, the whole-body forward reference, a learned ankle correction and the ankle wrench observer in one Gazebo Fortress run. Use this mode only in simulation.

## Reproduce the experiment

Start at the repository root. Use an isolated [AI environment](AI_ROADMAP.md#reproduce-on-linux-x86-64) for training and conversion. Train once or supply a trusted walking checkpoint from the [MuJoCo study](ai-walking.md). The exporter loads a Stable Baselines3 checkpoint, so only use checkpoints you trust. Choose new output paths.

```bash
python -m ai.train --task walk --seed 27 --rollouts 96 --output ai-runs/gait27
python -m ai.export_actor ai-runs/gait27/policy.zip ai-runs/gait27.npz
```

The exporter checks the network shape and compares deterministic actions for 2,048 input vectors against the original model. It saves the six weight and bias arrays. Training results can vary across environments.

Use a fresh Ubuntu 22.04 shell with the [Humble and Fortress dependencies](handoff.md) and no Python virtual environment. The ROS process uses NumPy for inference. The GUI needs a working display and RViz. Run these commands from the repository root.

```bash
scripts/build
python3 scripts/check_actor.py -v
python3 scripts/check_wrenches.py -v
scripts/run_integrated "$PWD/ai-runs/gait27.npz" "$PWD/integrated-runs" gui
```

Replace `gui` with `headless` for the same controller without windows. The launcher creates a fresh run directory, starts a local simulation, checks both controllers, then calibrates, walks, replays the recording and closes the simulator. Run one local ROS simulation at a time. The original `scripts/test continuous` and `scripts/test wholebody` modes require no learned weights. The [motion trials](lessons/14-mobility.md) and [policy comparisons](ai-walking.md) are separate MuJoCo experiments.

## What to check

- The planner sets step length, timing and limb targets. Shoulder, forearm, neck and head ranges come from measured joint states. The walk fails if any measured range is below 0.01 rad or either learned correction stays below 0.000001 rad in magnitude.
- The actor receives pitch, roll, IMU angular rates, gait phase and its previous action. Its pitch and roll corrections are each limited to 0.003 rad, one quarter of the training limit. They fade in and out over 0.5 s. The sum with classical feedback is limited to 0.04 rad per axis. The policy does not set foot placement or timing.
- Inspect `motion.csv` for learned and combined corrections in radians, `trial.csv` for tracking and `support.csv` for the [wrench estimates](lessons/14-wrench-validation.md). Use `transfers.csv` and `replay.log` to inspect all 20 transfers. Open `Foot loads.html` locally to explore the records. The chart keeps negative force estimates and shows missing margins as unavailable.
- The output directory also records source checksums, the policy digest and a compact `summary.json`. Run outputs, local training checkpoints and weights stay outside Git.

## Local results

Two level-ground runs of the integrated controller used Ubuntu 22.04, ROS 2 Humble and Gazebo Fortress. The maximum absolute difference from the original deterministic policy during conversion was 2.39e-7 or less.

| Run | Verified transfers | Travel (m) | Simulated time (s) | Peak learned correction, pitch / roll (rad) |
| --- | ---: | ---: | ---: | ---: |
| Headless pilot | 20 | 1.7787 | 50.294 | 0.002726 / 0.001955 |
| Gazebo and RViz | 20 | 1.7743 | 50.307 | 0.002741 / 0.001980 |

The graphical trial measured about 21.41 degrees of shoulder motion, 16.54 degrees of forearm motion, 6.20 degrees of neck yaw and 3.01 degrees of head pitch. Estimated standing load was 53.02 N per foot. During walking, 2,254 of 2,472 samples lacked a defined support margin and 117 samples had a negative estimated vertical load on at least one foot. Treat these as observer limitations. Replaying the same data checks consistency. Independent contact-force validation and matched comparisons with classical feedback in Fortress remain open. These trials demonstrate slow simulated stepping only.
