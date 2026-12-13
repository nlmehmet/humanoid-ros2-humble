# 13 · Continuous commands, intermittent contact

Start with a question that a video cannot answer. When one foot passes the other, what evidence would convince you the stance foot carried the robot? Use [stride.py](../../scripts/stride.py), [qualification.py](../../scripts/qualification.py) and the [protocol](../release-protocol.md) together.

## A moving reference

Let t measure simulated walking time. Divide by T = 2.5 s to obtain phase. Its integer part i is a zero-based step index and its fractional part u runs from 0 to 1. Choose stride increment d = 0.09 m. In the interior the stance x is id and the pelvis x is (i + u − ½)d. Subtract the pelvis before solving the leg IK. The forward pelvis velocity is d/T = 36 mm/s across landing boundaries. In the first interval use du²/2, with derivative du/T. At u = 1 position and velocity join the interior exactly. Mirror the ramp at the end. Twenty intervals end with the feet together at 19d = 1.71 m in the plan. Measure actual travel separately.

    normalized time    0        .24         .50         .76         1
    stance foot        ────────────────── planted ───────────────────
    swing foot         planted ────╭────── lift ──────╮──── planted
    pelvis x            →          →          →         →           →
    phase              transfer     single support       transfer

These are commanded phases. A pose near the floor alone cannot classify contact.

Set r = clamp((u − 0.24)/0.52, 0, 1). A polynomial matching position, zero velocity and zero acceleration at both ends needs six coefficients. The start removes the constant, linear and quadratic terms. Solve a+b+c=1, 3a+4b+5c=0 and 6a+12b+20c=0. This gives s = 10r³ − 15r⁴ + 6r⁵. Interpolate swing x with s. The height 16 H s²(1−s)² reaches H = 43 mm halfway through. At each integer phase the lateral shift 71 sin³(πt/T) mm crosses zero with zero slope. The sign changes the supporting side. Endpoint envelopes reduce the first and last lateral excursions near rest.

The software computes joint references from relative foot coordinates. It sends a point 80 ms ahead with a 90 ms trajectory horizon and trims ankle targets using measured IMU angles and rates. The target is refreshed roughly every 20 ms. The controller interpolates toward a moving target. Compare actual joints with the nominal reference at **measurement** time. A delayed trajectory may have low endpoint error and poor clearance. Phase is clock driven, with a safety stop on failed evidence. There is no online optimizer or terrain adaptation.

## From an ankle reading to a ground force

Use world z up. If R is the force the foot applies to its parent, Newton's law for the foot alone gives F_ground − R − mg e_z = ma. Rotate sensor readings into world axes. Add mg e_z and ma. A backward finite difference estimates acceleration from two successive interval velocities. For equally spaced interval centres Δ seconds apart, an error of 0.1 mm in the middle position contributes 2 × 0.0001/Δ² m/s², already 0.125 m/s² at Δ = 0.04 s. The estimate is delayed and can amplify noise.

Sum moments about the world origin. Include the ankle moment, the moment of the rotated ankle force at the ankle and the moment of the mass correction at the foot COM. Rotational inertia terms remain unmodeled. A vertical resultant Fz at (x,y,0) contributes (yFz,−xFz,0). Thus CoP = (−My/Fz,Mx/Fz). At low Fz that division is ill-conditioned. Keep missing values visible.

    contact time ── nearest within 10 ms ── ankle force time
                                                ↓
    link poses ── world transform ── mass and moment balance
                                                ↓
    world sole positions ─── slip          estimated loads

[Alignment](../../scripts/alignment.py) searches the two buffered wrench streams for a fresh pair, then matches each sole. A missing or empty match contributes zero estimated load. That alone cannot tell a lost packet from flight. The swing test also needs elevation and opposing load. The joint clock timestamps the observation. Pose and IMU arrivals can lag. Paired contact stamps do not synchronize the whole simulator.

## A falsifiable landing check

Suppose six samples 20 ms apart alternate between (100,0) N and (0,100) N. Trapezoidal integration gives 5 N s per side over 0.10 s. Both averages are 50 N although no individual reading exceeded 5 N on both feet. The transfer test also requires low soles and a simultaneous contact pair in the window. It supports a statement about load transfer over time. The instantaneous count in [replay.py](../../scripts/replay.py) answers a stricter, separate question. Never interpret chatter as proof of stable double loading.

## Is momentum essential?

The linear momentum estimate is mass times filtered COM velocity. At 0.036 m/s the 10.82 kg model carries about 0.39 kg m/s forward. That is evidence of motion. Establishing a dynamic necessity would require reliable support geometry, pressure and momentum through an interval where static equilibrium cannot explain the motion. A missing polygon, transient negative margin or a high commanded rate is insufficient. Compare the measured capture offset to support size. Treat the experiment as slow continuous stepping unless stronger evidence is available.

**Exercise.** Reduce the period by 20% at the same displacement and sketch the implications for contact and tracking.

**Solution.** Velocity scales by 1/0.8 = 1.25, acceleration by 1/0.8² ≈ 1.56. Horizontal reaction demand rises and a fixed 80 ms lead covers a larger phase fraction. Recalculate acceleration, tracking error and traction limits before changing speed. Keep the current evidence tied to its original parameters.
