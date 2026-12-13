# 08 · Inverted pendulum, ZMP and capture point

Imagine a point mass at horizontal x, constant height h and negligible change in angular momentum. Gravity pulls down. The floor reaction passes through the mass and intersects the floor at p. Similar triangles give horizontal force divided by vertical force equal to (x−p)/h. With vertical force mg and horizontal force mẍ,

$$\\ddot x=\\omega^2(x-p),\\qquad \\omega=\\sqrt{g/h}.$$

This is the linear inverted pendulum model (LIPM). Acceleration points away from the pivot. At h = 0.62 m and x−p = 0.03 m the acceleration is 0.475 m/s². A support point behind the mass accelerates it forward.

```text
          ● x → velocity
         /│
        / │ h
───────p──┴────────── floor
```

The zero moment point (ZMP) eliminates the horizontal components of the net moment at the support plane. Rearrangement gives p = x − hẍ/g under these assumptions. The measured centre of pressure and ZMP coincide for consistent planar contact wrenches. Angular momentum change and variable height break the simple LIPM prediction. Compare the pressure estimate with the model instead of silently equating them.

Define ξ = x + ẋ/ω. Differentiate and substitute the model to get ξ̇ = ω(ξ−p). With fixed p, the separation grows exponentially unless ξ=p. Placing support at ξ cancels the divergent mode. At 0.2 m/s the additional reach is 50 mm for h = 0.62 m. The gait caps its correction at 8 mm because this slow rig has limited validated reach.

**Exercise.** At x = 0.04 m, velocity 0.12 m/s and height 0.62 m, estimate ξ ≈ 0.070 m. If the nearest feasible support ends at 0.06 m, explain why constant support alone cannot capture the motion in this model.

[Kajita et al., 3D linear inverted pendulum](https://doi.org/10.1109/IROS.2001.973365) · [Pratt et al., capture point](https://doi.org/10.1109/ICHR.2006.321385)
