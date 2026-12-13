# 07 · Mass, pressure and support

The centre of mass c is the point with the same first moment as the entire robot. For link origins pᵢ, orientations Rᵢ, local inertial offsets dᵢ and masses mᵢ,

$$c=\\frac{\\sum_i m_i(p_i+R_i d_i)}{\\sum_i m_i}.$$

First rotate each relative link pose into the world using the model quaternion. Then apply the inertial offset. In `observations.estimate` all 21 bodies contribute, including the torso whose centre is 0.16 m above its origin. Moving a 0.6 kg link horizontally by 0.10 m moves a 10.82 kg system centre by 5.55 mm with all other bodies fixed.

```text
left contact points      o─────────o
                         │    • c  │
double support hull      │    + p  │
right contact points     o─────────o
```

Take the convex hull of contact points projected on the floor. The monotone chain removes clockwise turns. For each counterclockwise edge a→b, divide the signed cross product (b−a)×(c−a) by edge length. The smallest value is the signed edge margin. Negative means outside. With fewer than three noncollinear points the area margin is undefined. A static margin alone cannot predict a moving body's fate.

Fortress reports positions without per-point loads here. The ankle sensor reads the force exerted by the foot on the parent. For foot mass m, vertical reaction is Fz = Fankle,z + m(g + az). We neglect foot inertia during loaded stance. One side at rest gives 48.608 + 0.45 × 9.81 ≈ 53.02 N. Rotate each measured wrench into the world, add position cross force about the floor origin and include the foot weight correction at its centre. At z = 0 the resultant pressure point is (−My/Fz, Mx/Fz). A moment of −2 N m about y at 100 N gives x = 0.02 m. The estimate is sensitive to impacts, asynchronous samples and near-zero load. Treat unloaded feet separately.

**Exercise.** Compute the pressure location for 80 N at y = +0.08 m and 20 N at −0.08 m with zero local moments. Verify +0.048 m. Compare that with the unloaded geometric midpoint.

[Fortress contact source](https://github.com/gazebosim/gz-sim/blob/ign-gazebo6/src/systems/physics/Physics.cc) · [Joint wrench transform](https://github.com/gazebosim/gz-sim/blob/ign-gazebo6/src/systems/force_torque/ForceTorque.cc)
