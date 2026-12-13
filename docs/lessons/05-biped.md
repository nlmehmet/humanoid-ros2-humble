# 5 · From a fixed hip to a free biped

Run `scripts/test humanoid` after building inside the image. The full validation script also runs the previous experiments. To leave the headless world running in a sourced workspace, use `ros2 launch joint_lab simulate.launch.py humanoid:=true`.

The 20 coordinates describe two neck axes, three axes per arm and six per leg. The torso has no world joint. Gravity and ground contact determine the floating base. The torso frame sits between the hips. Each leg has yaw, roll and pitch at the hip, knee pitch, ankle pitch and ankle roll. The boxes use uniform density. Short hubs represent intersecting axes. Self-collision and motor dynamics remain simplifications.

## Why both feet matter

A slow stance is feasible when the vertical projection of the total centre of mass lies inside the convex hull of the contact patches. Compute the centre as Σ mᵢpᵢ / Σ mᵢ in one frame. A torso position alone is a proxy. The two foot centres lie at y = ±0.08 m, with width 0.14 m. When only the left sole supports the body, the nominal lateral interval is [0.01, 0.15] m. A lateral shift toward +0.08 m moves the heavy torso over that foot before the right foot lifts.

```text
two feet → crouch → shift left → swing right → land right
   ↑                                                ↓
re-centre ← land left ← swing left ← shift right ← centre
```

In `walk.py`, a lateral shift d and vertical reach H require hip roll atan2(−d,H). Project into the leg plane using √(H²+d²). For H = 0.55 m and d = 0.08 m, the reach is about 0.556 m. Use the planar inverse solver, then set ankle pitch to −(hip pitch + knee pitch) and ankle roll to −hip roll to keep the sole approximately horizontal. Rigid transforms compose in order. Rotate the foot origin by the model quaternion before adding the model translation to recover its world coordinates.

## Balance experiment

An ankle pitch bias of +0.04 rad produces a negative torso pitch with both soles flat. Read the simulated torso orientation and add that measured pitch to both biased commands. A measured −0.039 rad would leave a +0.001 rad command. Require an initial lean between 0.025 and 0.06 rad, then a residual below 0.005 rad. This single feedback correction tests a small induced lean. Continuous disturbance rejection requires a faster feedback loop and separate push tests.

The probe monitors torso tilt below 0.15 rad and height above 0.53 m. Three simulated seconds of standing precede the lean. Each movement gets a two-second command and 0.3 s to settle. At phase boundaries check lateral shift within 15 mm and foot-frame height within 12 mm. The ankle frame sits 60 mm above the sole, so a 95 mm reading corresponds to 35 mm nominal lift. Require both feet and the torso to advance at least 40 mm for a planned 60 mm step. These margins separate the requested movements from standing still. Ground reaction forces are unmeasured.

## Exercises

1. Show why a fixed command to one ankle cannot guarantee torso rotation when another foot constrains the base. Compare pitch and roll disturbances.
2. Compute the single-support lateral margin for a centre of mass at y = 0.035 m. The nearer edge is 25 mm away.
3. For a linear inverted pendulum of height 0.6 m, estimate the capture point x + v√(h/g) at x = 0 and v = 0.2 m/s. The result is about 49 mm ahead. Discuss how this changes foot placement during faster walking.

## Cloud run, 2026-12-13

From the leg implementation plus this feature, scripts/build and scripts/test humanoid exited 0 on image f9d2a2dedbd9. Gazebo showed a standing height of 0.6600 m, lean magnitude 0.0400 rad and corrected tilt 0.0000 rad at four decimals. Lift heights above the standing reference were about 35 mm on both sides. Final forward displacement was 60.0 mm at the torso, 59.992 mm at the left foot and 59.993 mm at the right foot. The final posture was a stable crouch at z = 0.6100 m. This was one slow right step followed by left catch-up on level ground.
