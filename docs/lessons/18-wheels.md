# 18 · Steering the humanoid with two wheels

The walking controller planned foot placements. The rolling controller instead asks for a speed along the torso's forward axis and a turn rate about the vertical. The wheel contacts constrain sideways motion. A turn and a short drive can put the body to one side, but a single lateral velocity command cannot.

## Predict a curve

In [the model](../../src/joint_lab/urdf/rolling_base.xacro), both wheel axes point along +Y. The contact lines are 0.46 m apart. If the center advances at v m/s and turns left at w rad/s, the left and right tires follow different radii. Their forward speeds differ by 0.46 w. Divide each speed by the 0.10 m wheel radius to get the joint rates.

    left  = (v − 0.23 w) / 0.10
    right = (v + 0.23 w) / 0.10

**Try it.** Hold W, then add A. Predict the steady wheel rates. Release W while holding A. Which wheel changes direction?

**Solution.** W requests 0.42 m/s and A requests 1.2 rad/s. The combined command gives +1.44 and +6.96 rad/s. A alone gives −2.76 and +2.76 rad/s. The inside wheel reverses. The rates take time to change because the [controller](../../src/joint_lab/config/wheels.yaml) limits acceleration.

## Measure what moved

Compare the two wheel readouts with world X, Y and heading in the panel. During a pivot, the wheels can roll a significant distance while the center barely translates. The display uses Gazebo's world pose for travel and joint feedback for wheel rates. Wheel odometry is available separately on `/drive/odom`. Differences can arise from contact slip or timing.

**Stopping exercise.** At 0.42 m/s and 0.8 m/s² constant deceleration, how far does the robot roll after braking starts?

**Solution.** Speed squared divided by twice the deceleration gives approximately 0.110 m. A missing browser packet also takes time to detect. The input timeout uses wall time, while the drive controller integrates simulation time. Check both clocks before comparing this calculation to a recorded outage.

## Try the round robot

Choose Forward and back. During forward travel the two wheel rates have the same positive sign. While the body rolls backward, both become negative. Watch the X coordinate change even though the robot keeps facing the same way.

Why does the robot finish slightly away from where it started? The browser sends two timed speed requests. The arrival time of each request and the braking interval affect travel. To stop at a particular coordinate, a controller would have to measure remaining distance and choose the braking point accordingly. Compare the two measured runs in the [guide](../wheels.md).

## Compare a key release with a stop

Click the Gazebo view. Hold ↑, release it and watch the wheels slow down. Now hold ↓, press Space and release Space while still holding ↓. The wheels should stay stopped until you release and press a direction again. Switching to another window clears the held directions too.

The GUI sends the current directions to the driver. Releasing a key clears its direction. A brake clears all directions and centers the upper body. Both commands request zero wheel speed, and the acceleration limit determines how far the robot keeps rolling. Watch the speed readouts reach zero before measuring the distance.
