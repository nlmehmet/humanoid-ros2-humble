# 2 · From a frame tree to a physical model

A link describes a rigid body. A joint constrains the relative transform of two links. In URDF a joint origin locates the child frame in the parent at zero displacement. The axis is expressed in the joint frame. This tree has one generalized coordinate.

```text
world (+z up, +x forward, +y left)
  └── anchor, fixed at z = 0.80 m
       └── base
            └── pitch, +y axis at world z = 0.75 m
                 └── arm
                      ├── centre of mass at local z = −0.15 m
                      └── tip at local z = −0.30 m
```

## Rotation and translation

The cart lesson used a prismatic coordinate s measured in metres. Its transform adds s times a unit axis. A revolute coordinate q is an angle in radians. The right-hand rule about +y gives

$$R_y(q)=\\begin{bmatrix}\\cos q&0&\\sin q\\\\0&1&0\\\\-\\sin q&0&\\cos q\\end{bmatrix}.$$

For a downward rod, multiply this matrix by (0, 0, −L) and add the pivot. The tip is at (−L sin q, 0, 0.75 − L cos q). At +0.5 rad the tip moves toward negative x to (−0.14383, 0, 0.48673) m. At −0.5 rad only x changes sign. This sign test catches a reversed axis before adding a knee.

## Walk through the Xacro

Open `src/joint_lab/urdf/swing.urdf.xacro`. The body macro generates one link per call. Its dimensions drive the visible box, collision volume and inertia. Visual geometry determines appearance, collision geometry determines contact, and inertial data determines acceleration under force. Each has its own origin relative to the link. The arm frame belongs at the hinge and its three boxes of data use a centre 0.15 m below it. Moving the joint origin instead would move the pivot.

For a uniform box, integrate squared perpendicular distance against mass. Each centred coordinate contributes its squared side length divided by 12. Symmetry cancels products of inertia. For the 0.6 kg arm with sides 0.04, 0.04, 0.30 m,

$$I_{yy}=m(x^2+z^2)/12=0.00458\\;\\mathrm{kg\\,m^2},\\quad I_{zz}=0.00016\\;\\mathrm{kg\\,m^2}.$$

The parallel-axis theorem gives hinge inertia 0.00458 + 0.6 × 0.15² = 0.01808 kg m². Enter the centre inertia in URDF because the inertial origin already includes the displacement. Gravity contributes a restoring torque −mgL sin(q)/2, about −0.423 N m at +0.5 rad. The declared 5 N m budget exceeds this static load. Position-mode tracking alone cannot validate a motor's torque curve.

## Exercises

1. Double the rod length while keeping mass fixed. Compute hinge inertia again. Check against 0.07208 kg m².
2. Replace the hinge with a vertical slide on paper. Which coordinate has constant tip velocity for a constant command rate? The slide has constant Cartesian velocity. Rotation has constant speed but changing direction.
3. Predict the maximum vertical rise at ±1 rad. Compare your result to 0.30(1 − cos 1) ≈ 0.138 m.

[Humble URDF tutorials](https://docs.ros.org/en/humble/Tutorials/Intermediate/URDF/URDF-Main.html) · [REP 103](https://www.ros.org/reps/rep-0103.html)
