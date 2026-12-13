# 11 · Disturbance recovery

Force changes momentum over time. Impulse J = ∫F dt has units N s. A 1600 N force for one 0.001 s physics iteration is 1.6 N s. An unconstrained 10.82 kg mass would acquire Δv ≈ 0.148 m/s. Ground reaction and body rotation change this response. The LIPM estimate Δv/ω ≈ 37 mm suggests a change in capture position. A 1600 N continuous force would be a very different experiment.

```text
stand → one update of +X force → sample IMU and loads for 2.25 s
                                            ├── recovered → increase impulse
                                            └── failed → stop and retain trace
```

The Fortress ApplyLinkWrench system consumes the model command on its canonical link. `Lab.disturb` commands one instantaneous wrench and measures elapsed simulation time from publication. It does not independently time the physics callback. The 20 ms probe can under-sample the peak. The initial sweep tests double support with no forward command. Recovery means a detectable excursion, final bilateral loading and remaining within ±0.01 rad after entry by 2 s. A response entirely inside the band has no measurable re-entry time.

## Worked cloud sweep

The 300 ms ankle command horizon in source b667f1f gave these sampled values on one run. The excitation is a commanded impulse.

| N for 1 ms | N s | Peak absolute pitch change (rad) | Outcome |
| ---: | ---: | ---: | --- |
| 200 | 0.2 | 0.000099 | Inside throughout |
| 400 | 0.4 | 0.000307 | Inside throughout |
| 800 | 0.8 | 0.000905 | Inside throughout |
| 1600 | 1.6 | 0.006487 | Inside throughout |
| 2400 | 2.4 | 0.015007 | Re-entered at 1.281 s |
| 3200 | 3.2 | 0.027495 | Failed by deadline |

Run `scripts/test push` for the first four. `scripts/test stress` adds the last two and returns nonzero at the first failure. A 35 ms correction experiment at 4d86470 reached 0.0471 rad and failed at 2.4 N s. Earlier 150 ms trials at 2.4 N s disagreed. Changing command horizon affects rocking, and runs vary with timing. These observations do not establish a reliable recovery limit or a causal improvement over passive contact.

**Exercise.** Design ten trials at each of three impulse levels with randomized direction and phase. Record the number recovered, median re-entry time and worst tilt. Why would reporting only recovered trials bias the average?

[Fortress instantaneous and persistent wrench implementation](https://github.com/gazebosim/gz-sim/blob/ign-gazebo6/src/systems/apply_link_wrench/ApplyLinkWrench.cc)
