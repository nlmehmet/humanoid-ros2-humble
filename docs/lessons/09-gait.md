# 09 · Generate a step, then verify it

A phase has a duration and an endpoint in hip coordinates. The state machine in `scripts/gait.py` keeps the lateral shift, vertical reach and two foot x offsets. The feet remain fixed in world x during a transfer because the same hip translation is subtracted from both offsets. During swing only one foot advances. Positive y is left.

```text
stand → bend → transfer → swing → re-centre → loaded on both soles
                  ↑                              │
                  └──────── swap sides ──────────┘
```

Let u be elapsed time divided by duration, clamped to [0,1]. Six constraints specify the initial and final values, speeds and accelerations. Solving for a fifth-degree polynomial gives s = 10u³ − 15u⁴ + 6u⁵. Differentiation gives 30u²(1−u)², zero at each end. Interpolate x = x₀ + s(x₁−x₀). Use a symmetric arch z = 64H[s(1−s)]³. At u = 0.5 the bracket equals 0.25 and z = H. At quarter time s ≈ 0.1035, so the foot stays low while accelerating. The physical command follows a rolling horizon, so measured lift can be smaller.

Example: with right foot 40 mm behind the left, move it to 40 mm ahead. Its 80 mm displacement in 1.6 s gives average speed 0.05 m/s and peak reference speed 1.875 times that. The first step starts level and travels half as far. `Gait.step` adds a bounded velocity term. The knee bends as the desired reach shortens. `walk.posture` maintains approximately horizontal soles.

The names double and single describe planned phases. Measure contact separately. A low sole can carry almost no weight. Our first attempts ended before load transferred. We now return toward the midpoint and require three consecutive bilateral load observations before advancing. These pauses make this a quasi-static gait.

**Exercise.** Work out s at u = 0.75. Use symmetry to check your answer. Then halve the duration. Peak velocity doubles and peak acceleration quadruples. Explain why a trajectory that looked safe at low speed may slip.
