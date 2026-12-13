# 15 · Learning an ankle correction

A robot can finish upright and still be moving. At +4 N s the pitch trim held the robot below the tilt limit, yet it missed the settling criterion. Open the [trial table](../../evidence/ai-balance.csv) and compare the rows for `trim` and `seed17`.

## What can the policy see?

At 50 Hz, [Balance](../../ai/balance.py) supplies four numbers.

| Input | Normalization | Meaning |
| --- | --- | --- |
| Torso pitch | Divide by 0.05 rad | Which way is the robot leaning? |
| Body angular velocity about y | Divide by 1 rad/s | Is the lean growing? |
| Torso origin velocity along world x | Divide by 0.3 m/s | How fast is the base moving? |
| Last ankle target | Divide by 0.04 rad | Where did the previous command leave the servo target? |

The agent cannot read the applied force or its timing. It also lacks the full joint state. Two different mechanical states can therefore produce the same observation. A feedforward policy has to choose the same action in both cases.

One scalar action in [−1, 1] shifts both ankle targets. A command of 1 requests 0.04 rad. Starting from zero, the first target reaches 0.03 rad because of the slew limit. Repeating the command reaches 0.04 rad on the next tick.

## How does learning work?

For tilt θ, pitch rate ω, forward velocity v and applied target q, each tick earns

```text
cost = (θ/0.05)² + 0.15 ω² + 0.1 (v/0.3)² + 0.02 (q/0.04)²
reward = exp(−cost) − 5 × failure
```

The target term penalizes large corrections. It does not measure energy. Proximal policy optimization (PPO) samples actions during training. The critic estimates future discounted reward. An action that performs better than expected has positive advantage. PPO clips the probability ratio in its objective to limit the incentive to change the policy too much on one batch. The [evaluation](../../ai/evaluate.py) uses the deterministic policy output.

## Exercise

For a 4 N s pulse lasting 0.1 s, calculate the constant force and the number of physics steps. Compare peak tilt for pitch trim and seed 17 in the positive direction. Does this establish that the learned controller is better at walking?

**Worked answer.** Force is 4 / 0.1 = 40 N. The solver takes 0.1 / 0.002 = 50 steps across five control intervals. Peak tilt decreases from 0.12880 rad to 0.10002 rad, about 22%. The feet start side by side, the targets describe a straight stance and there is no walking command. To test walking we need a gait reference, alternating contacts and measured travel. See the [experiment roadmap](../AI_ROADMAP.md).

## References

[Gymnasium environment API](https://gymnasium.farama.org/api/env/) · [MuJoCo 3.3.7 modeling](https://mujoco.readthedocs.io/en/3.3.7/modeling.html) · [Stable-Baselines3 PPO](https://stable-baselines3.readthedocs.io/en/v2.7.1/modules/ppo.html) · [Original PPO paper](https://arxiv.org/abs/1707.06347)
