# Robot specifications

Proposed educational target: 20 actuated degrees of freedom (2 neck, 4 shoulders, 2 elbows, 6 hips, 2 knees, 4 ankles). Start with one revolute joint and expand incrementally.

Dimensions, masses, inertia, torque limits, joint ranges and contact parameters are not yet determined. Derive and validate them before simulation. No physical robot is assumed.

Swing rig in SI units: fixed 1 kg base at z = 0.80, pitch about +Y at z = 0.75, 0.60 kg uniform 0.04 × 0.04 × 0.30 m arm. Limits ±1 rad, 2 rad/s and 5 N m. See docs/lessons/02-mechanics.md for inertia.

The first full model implements all 20 proposed coordinates. The leg segments retain the swing geometry. Hip spacing is 0.16 m, sole dimensions 0.24 × 0.14 m. Full-body hinges use 3 rad/s and 20 N m nominal limits. The uniform-box model is an educational approximation.

The 21 uniform box inertias sum to a 10.82 kg model mass. The instrumented floor and sole friction coefficients are 1. See the physical audit in docs/gait-results.md.
