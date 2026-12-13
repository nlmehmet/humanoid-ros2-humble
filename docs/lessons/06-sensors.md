# 06 · Sensors and state estimation

A measurement needs a frame, a time and a physical interpretation. In the sensed world, gravity points down, the torso x-axis points forward and y points left. A body-mounted accelerometer measures specific force **f** = Rᵀ(**a** − **g**). A stationary level sensor therefore reads approximately +9.81 m/s² vertically. A gyro measures angular velocity. Integrating a constant bias of 0.01 rad/s for a minute creates 0.6 rad of drift.

```text
Fortress IMU → quaternion and rates → attitude correction
ankle load cells + contact points → net reaction and support
model pose + relative links → world coordinates → COM and slip
joint encoder timestamps → experiment clock
```

The IMU plugin in `config/lab.sdf` supplies ideal orientation. In `Lab.tick`, R maps torso coordinates into world coordinates. For yaw-pitch-roll order, R₃₁ = −sin θ, so pitch is asin(−R₃₁). Roll uses atan2(R₃₂,R₃₃). These formulas become ill-conditioned at vertical pitch. The standing experiment stops well before that.

The observer uses latest messages, with arrival ages measured on the joint clock. Pose updates and joint samples can differ in time. The filtered COM velocity uses v ← v + α(Δc/Δt − v), with α capped at one. For Δt = 0.03 s and filter time 0.15 s, α = 0.2. A raw 0.1 m/s estimate moves an initially zero estimate to 0.02 m/s. Filtering trades delay for reduced jitter. Gazebo ground truth supplies pose. An onboard observer would need kinematic contact constraints, calibrated biases and clock synchronization.

**Exercise.** Place an accelerometer in a stationary torso pitched by +0.1 rad. Calculate its x reading and explain why integrating that value as world acceleration would invent motion. Check your answer against −9.81 sin(0.1) ≈ −0.979 m/s².

[Fortress IMU implementation](https://github.com/gazebosim/gz-sim/tree/ign-gazebo6/src/systems/imu) · [ROS IMU conventions](https://www.ros.org/reps/rep-0145.html)
