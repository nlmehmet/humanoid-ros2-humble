# 10 · Closing the balance loop

An open-loop plan predicts where the foot should go. A feedback controller compares observation with a desired state and updates the command. Here the reference torso angle is zero and a positive ankle pitch rotates the supported torso in the negative direction. That sign convention explains why the compensation adds the measured pitch.

```text
phase → predicted joint targets → ankle corrections → trajectory controller
                                      ↑                     ↓
                            IMU angle and rate ← floating torso
```

`Lab.send` combines pitch and pitch rate using 0.15 and 0.003 s, and roll and roll rate using 0.08 and 0.002 s. A pitch of 0.020 rad with rate −0.1 rad/s gives +0.0027 rad. Corrections saturate at ±0.04 rad. A new 150 ms position segment is sent roughly every 20 ms, sampling 140 ms ahead. A shorter horizon caused sharper transients. The measured RMS includes all 20 joints against the simultaneous nominal plan, including stationary joints and deliberate corrections. It understates error on the active axes alone.

Velocity feedback operates once per step. For a filtered forward speed of 0.02 m/s, the capture-point term at 0.62 m height adds about 5 mm. A moving robot needs new support farther ahead. The correction is limited to ±8 mm. This is a heuristic. A full controller would optimize a feasible sequence with friction, torque and pressure constraints.

## Torque experiment

On the anchored rig select `scripts/test effort`. A separate forward controller writes effort. The rigid pendulum obeys Iq̈ = τ − bq̇ − mgℓsin(q). We request τ = 3(qᵣ−q) − 0.4q̇ + mgℓsin(q), clamped to ±5 N m. At rest at q = 0.25 rad and zero error, holding torque is about 0.218 N m. The motor model omits gearbox friction, current dynamics and sensing noise. The floating biped retains position control.

**Exercise.** For I = 0.01808 kg m² and b = 0.05 N m s/rad, estimate the gravity-compensated small-signal natural frequency √(3/I) and damping ratio (b+0.4)/(2√(3I)). Expect about 12.9 rad/s and 0.97. Discuss the effect of sensor delay.

[Humble effort command implementation](https://github.com/ros-controls/gz_ros2_control/blob/humble/gz_ros2_control/src/gz_system.cpp)
