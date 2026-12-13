# Assisted walking in MuJoCo

The robot completed 20 alternating steps in each of 12 trials. All four controller configurations finished. The main benefit of the learned correction was a smaller peak torso tilt. Tracking of the nominal joint angles became slightly less accurate.

![Simulated humanoid crossing a marked floor](ai-walk.gif)

The replay shows seed 17 with no push at 4× speed. Marks on the floor are 25 cm apart. The 52 s simulation includes one second of preparation and one second of observation after the walk.

[Protocol fixed before tuning](ai-walk-protocol.md) · [12 trials](../evidence/ai-walk/summary.csv) · [240 steps](../evidence/ai-walk/steps.csv) · [Timed standing trials](../evidence/ai-timed.csv) · [Lesson 16](lessons/16-residual-walking.md)

## Measurements

Each configuration faced the same three cases on level ground. One case had no pulse. The others applied ±8 N to the torso along world x for 100 ms starting 1.20 s into step five. The commanded walk lasted 50 s. Each run started from a fresh bent-knee stance. Right foot swung first.

| Ankle correction | Trials passing | Travel range (m) | Worst tilt (rad) | Worst stance motion (mm) | Worst joint RMS (rad) |
| --- | ---: | ---: | ---: | ---: | ---: |
| None | 3/3 | 1.7215–1.7221 | 0.0800 | 4.70 | 0.01136 |
| Classical | 3/3 | 1.7280–1.7291 | 0.0640 | 3.01 | 0.01141 |
| Classical + PPO 17 | 3/3 | 1.7309–1.7312 | 0.0598 | 2.67 | 0.01165 |
| Classical + PPO 27 | 3/3 | 1.7185–1.7207 | 0.0522 | 2.24 | 0.01200 |

All measured speeds were 0.0343–0.0347 m/s. The smallest peak sole-centre lift was 31.15 mm. Each step included a sample with clearance ≥20 mm, swing load below 5 N and stance load above 50 N. Both loads then reached at least 5 N together. Ground forces come from MuJoCo contacts transformed to world coordinates. No ankle pressure estimate enters the policy.

Peak tilt fell by approximately 7% and 19% relative to classical feedback. The corresponding worst-case RMS joint errors rose by roughly 2% and 5%. Seed 17 drifted about 10 mm sideways in the backward-pulse case. Maxima cover the entire run, so they do not isolate the response to the pulse. These three deterministic cases are too few to establish robustness. The planner determines step length and timing. This is slow assisted stepping in simulation.

## Balance with randomized timing

With 30 paired disturbances at varying times, fixed targets settled 24 times, pitch trim 21, PPO with world velocity 29 and PPO without it 28. Both learned policies also settled in the quiet case, with small peak biases of 0.00439 and 0.00451 rad respectively. The one-case difference gives limited evidence about velocity sensing. The reduced policy observes simulated pitch, pitch rate and its previous target. The reward still uses simulator velocity during training. Both policies used training seed 17. The [original experiment](AI_ROADMAP.md) used different cases and timing.

## Reproduce

Follow the [CPU environment setup](AI_ROADMAP.md#reproduce-on-linux-x86-64) through dependency installation. From a clean checkout with the virtual environment active, run the following commands. The named run directories must be new.

```bash
python -m unittest ai.test_balance ai.test_walking -v
python -m ai.train --task velocity --seed 17
python -m ai.train --task imu --seed 17
python -m ai.evaluate --timed ai-runs/velocity-seed17 ai-runs/imu-seed17 --csv ai-runs/timed.csv
python -m ai.train --task walk --seed 17 --rollouts 96 --output ai-runs/gait17
python -m ai.train --task walk --seed 27 --rollouts 96 --output ai-runs/gait27
python -m ai.walk_eval ai-runs/gait17 ai-runs/gait27
```

Results go to `ai-runs/walk-results/`. Training writes a monitor log and checkpoint for each local run. For an optional headless replay on Linux with EGL and FFmpeg installed, use a new output file.

```bash
MUJOCO_GL=egl python -m ai.preview ai-runs/gait17 ai-runs/walk.gif
```

## Modeling choices and limits

- [Walking](../ai/walking.py) reuses the release pelvis progression and inverse kinematics. It changes the lateral motion, lift and reach timing for MuJoCo. The reference remains continuous over 20 swings. The root moves only through physics. Pulse trials add a known external force.
- The original direct reference sometimes moved the stance foot over 40 mm. A development run with increased roll damping still exceeded the 10 mm limit on two steps. We retained that limit. Walking now assumes 0.005 kg m² of reflected inertia at each hinge, with servo gains of 340 N m/rad and 16 N m s/rad. The floor model uses an elliptic friction cone, impedance ratio 10 and a 15 ms contact time constant. All controllers share these settings. They are modeling assumptions and have no hardware calibration. The original standing model is unchanged.
- The ankle feedback term uses 0.15 times pitch plus 0.003 times pitch rate, and 0.08 times roll plus 0.04 times roll rate. The roll damping is higher than in the ROS controller. PPO adds up to 0.012 rad per axis. Total ankle correction is clipped to ±0.04 rad. Targets interpolate at 500 Hz with a 3 rad/s slew limit. Measured speeds in the CSV are sampled at 50 Hz. Effort is capped at 20 N m. The model omits self-collision.
- Each walking policy trained for 49,152 control steps on four-swing prefixes. The signed training pulse varied within ±1 N s and began during step two or three. [Evaluation](../ai/walk_eval.py) used deterministic actions on the entire route. No checkpoint was selected on the qualification trials.
- A useful next test is to change pulse timing, add lateral disturbances and vary actuator inertia independently of training. Recheck contact loads and foot motion before trying the controller in Gazebo. No learned policy is connected to ROS or hardware.
