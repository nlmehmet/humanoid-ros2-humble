# 17 · Steering between transfers

Use [the live control guide](../teleop.md) to start the simulator. Hold W,
then change to S while one foot is raised. Observe the requested direction,
the phase and the transfer count. The request changes first. Reversing a foot
in midair would abandon the landing target used by the support check.

## Two clocks

The browser sends the current state of the controls. Each sample renews a
350 ms lease measured on the host's monotonic clock. A paused simulation
cannot extend the lease. When joint states resume, the node reads the latest
request and checks its age before deciding on another stride.

The gait uses joint-state time. This keeps swing duration and sensor alignment
consistent when graphics slow down the simulator. [The trial](../../scripts/teleop.py)
still calls the sensed controller on every tick. Each support change must show
an unloaded foot in the air, a loaded stance, limited slip and a bilateral
landing window. Missing evidence ends the run.

## From velocity to a foot target

Read [the step planner](../../scripts/live_gait.py). At the start of a forward
step let the stance foot be at zero, the trailing foot at −a and the next
target at b. For normalized time u between zero and one, the pelvic reference is

```text
p(u) = (b u² − a (1 − u)²) / 2
```

It starts at −a/2 and ends at b/2. Its endpoint speeds are a/T and b/T for
step time T. The next step uses b as its incoming distance. A closing step
sets its outgoing distance to zero. Matching speeds this way lets the robot
decelerate into a centered stance without resetting the joints or the world.
During turns, use the change in world foot yaw, wrapped to ±π, to check direction.

## Exercise

At full speed, release W 0.8 simulated seconds into an opening step.
Predict the remaining time to hold and the nominal total distance. Find the
first zero command in `commands.csv` and compare the next hold timestamp.
Why might the panel show a different duration?

**Worked solution.** The remaining swing takes 1.7 s. Add 2.5 s for the
closing step and 0.29 s for the final transfer check. The estimate is 4.49 s
from the accepted zero command. Nominal travel is 0.036 × 2.5 = 0.09 m.
The measured displacement includes slip and tracking error. Input sampling,
the control tick and browser refresh add timing uncertainty. The 350 ms
watchdog runs on a separate clock and only applies when messages stop arriving.
