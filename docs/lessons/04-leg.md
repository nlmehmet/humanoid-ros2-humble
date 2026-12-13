# 4 · A two-link leg

Run `python3 scripts/leg.py` and then `scripts/test leg` in a built workspace. The launch option `leg:=true` adds the shin. The first link now acts as a thigh. The hip is fixed in space. Each segment is 0.30 m long.

```text
hip ●
     \ h
      ● knee
     / h+k
    ● ankle
```

## Derive both directions

Measure angles about +Y from the downward vertical. The knee's rotation is relative to its parent. Sum the two rotated vectors:

$$x=-L(\\sin h+\\sin(h+k)),\\quad z=-L(\\cos h+\\cos(h+k)).$$

Equal links make an isosceles triangle. Its bisector has direction atan2(−x, −z), and its diagonal has length r = 2L cos(k/2). Choose the positive knee solution k = 2 acos(r/2L), then subtract k/2 from the direction to get h. At (0, −0.55) m this gives h = −0.411138 and k = 0.822276 rad. The knee bends forward while the ankle remains below the hip.

The Jacobian determinant has magnitude L² |sin k|. Near full extension, a tiny change in reach can require a large knee-rate change. The inverse routine rejects zero radius, excessive reach and solutions outside the selected branch's limits. Exercise: explain why (0, −0.20) is geometrically reachable yet fails the 2 rad knee limit. Compute k ≈ 2.462 rad.

## Cloud verification on 2026-12-13

The 361 angle pairs round-tripped within 1e−9 rad. Four invalid goals raised ValueError. Headless leg and single-mode regression tests exited 0 on the retained Humble image. The same joint dwell contract applies. A 0.01 rad error per hinge bounds the ankle error by 0.60 × 0.01 + 0.30 × 0.01 = 0.009 m using arc length.

| Hip-relative x, z (m) | Max joint endpoint error (rad) | Reconstructed ankle error (m) | Settling (s) |
| --- | ---: | ---: | ---: |
| 0, −0.55 | 1.314e−11 | 1.576e−12 | 1.994 |
| 0.10, −0.50 | 1.895e−10 | 6.131e−11 | 1.955 |
| −0.10, −0.50 | 9.417e−11 | 4.817e−11 | 1.963 |
| 0, −0.55 | 4.574e−10 | 1.811e−10 | 1.943 |

Forward kinematics uses the measured joint positions. An independent world-frame ankle sensor would additionally test geometric calibration.
