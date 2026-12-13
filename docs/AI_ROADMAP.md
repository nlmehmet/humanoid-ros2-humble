# AI locomotion · standing balance first

The first experiment asks whether a learned ankle correction can help this robot settle after a push. It runs on CPU without ROS. The [v0.1.0 walking controller](release.md) and its Gazebo checks remain separate.

## Measured result

All three trained policies settled after both ±4.0 N s pulses. The pitch trim kept the model upright at those impulses but did not settle within the trial. **Every controller crossed the tilt cutoff at both ±4.8 N s.** At zero impulse the learned policies introduced 0.0049–0.0086 rad of peak tilt while the two reference controllers stayed upright with zero measured tilt.

![Measured peak tilt for each signed impulse and each controller](ai-balance.png)

| Controller | Settled on grid / 11 | Settled on random set / 20 | Failed on random set / 20 |
| --- | ---: | ---: | ---: |
| Fixed joint targets | 7 | 14 | 4 |
| Classical pitch trim | 7 | 12 | 3 |
| PPO seed 7 | 9 | 18 | 2 |
| PPO seed 17 | 9 | 19 | 1 |
| PPO seed 27 | 9 | 19 | 1 |

[All 155 trials](../evidence/ai-balance.csv) include early exits. Each controller sees exactly the same 11 grid points and 20 independent draws from a uniform distribution on [−4.8, 4.8] N s with evaluation seed 1001. Only the training seed changes between PPO rows. These are paired comparisons on one model. A new draw changes the pulse magnitude and direction, while timing, contact physics and initial posture stay fixed.

A trial lasts 3 s. We apply a constant force to the torso centre of mass along world x from 0.4 to 0.5 s. Every 20 ms we check height and tilt. Height below 0.53 m or tilt above 0.15 rad ends the trial as a failure. Settling requires a full trial with tilt at most 0.015 rad and absolute body pitch rate at most 0.1 rad/s throughout the last 20 samples. Some trials finish upright without settling. Peak and RMS include only samples before and including exit. An early exit can hide later tilt growth.

## Reproduce on Linux x86-64

Cloud tests used Debian 13, Python 3.12.14 and CPU PyTorch. Run from the repository root in a fresh virtual environment. Leave the ROS environment separate.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu
python -m pip install -r ai/requirements.txt
python -m pip check
python -m unittest ai.test_balance -v
for seed in 7 17 27; do
    python -m ai.train --seed "$seed"
done
python -m ai.evaluate ai-runs/seed7 ai-runs/seed17 ai-runs/seed27
python -m ai.plot ai-runs/results.csv ai-runs/results.png
```

Each run takes 64 rollouts of 512 steps. The trainer saves episode returns and a final checkpoint under the ignored `ai-runs/` directory. For a quick pipeline check use `python -m ai.train --rollouts 1 --output ai-runs/smoke` and `python -m ai.evaluate ai-runs/smoke --csv ai-runs/smoke.csv`. Training refuses to overwrite an existing run. Choose a new output directory for reruns. Load only trusted local checkpoints. Dependency and CPU differences can change the results.

## What the comparison covers

- [Model](../ai/model.py) expands the repository Xacro, skips the ROS integration tags and adds a floating base, a level floor and position servos. The 21 moving links weigh 10.82 kg. The solver uses a 2 ms step. Joint torque limits come from the URDF. Servo gains are 240 N m/rad and 12 N m s/rad. The model only checks collisions against the floor because several joint hubs overlap.
- [Environment](../ai/balance.py) uses one shared ankle pitch command with a ±0.04 rad limit. The target can move by 0.03 rad per 20 ms. Actual joint speeds can differ from target speeds. The URDF speed limit is not enforced by these servos. The other 18 targets stay at zero.
- [Training](../ai/train.py) uses PPO with two 32-unit hidden layers in each network. [Lesson 15](lessons/15-ai-balance.md) explains observations and reward. Simulator velocity gives the policy information the current Gazebo pitch trim does not use.
- [Evaluation](../ai/evaluate.py) runs deterministic actions. Fixed means zero targets with the servos active. Trim uses the pitch term from [experiment.py](../scripts/experiment.py) on the same straight stance. The original gait planner, ROS message delays and Gazebo contact model are outside this test. Pulse duration also differs from the release trials. These numbers cannot establish a new Gazebo recovery limit.

## Follow-up

The [timed balance and walking study](ai-walking.md) covers the velocity comparison and the first MuJoCo walking trials. Sensor transfer to Fortress and independent force checks remain open.

## Original experiment plan

1. **Sensor parity.** Repeat the paired test without world velocity. Randomize pulse time and include quiet episodes to measure steady bias. Log ankle speeds, effort and foot slip.
2. **Contact checks.** Compare the [analytic wrench checks](https://github.com/nlmehmet/humanoid-ros2-humble/tree/feature/humanoid-wrench-validation) with independent simulator loads. Keep estimated pressure out of the feedback loop until validated.
3. **Standing in Fortress.** Compare fixed stance, trim and the learned correction under matching timing and command limits. Repeat the original regressions with the policy disabled.
4. **Walking.** Start with lateral weight transfer and foot clearance. Only then add residual corrections to the existing step planner. Report travel, tracking, slip and falls against the original protocol.

Simulation only. No model has been connected to robot hardware.
