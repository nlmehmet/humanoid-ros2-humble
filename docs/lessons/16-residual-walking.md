# 16 · What did the ankle policy learn?

The [walking environment](../../ai/walking.py) gives the simulated robot a sequence of joint angles. Inverse kinematics places the feet relative to the hips. The physics solver determines whether either foot supports the robot and whether the torso moves forward.

Every 20 ms the controller starts from the reference. It adds an attitude correction, then a small adjustment from PPO. This last part is called a residual. A positive pitch residual goes to both ankle pitch joints. A roll residual goes to both foot roll joints. The policy sees pitch, roll, their body rates, sine and cosine of gait phase and the two prior actions. The phase repeats after **two** swings, which lets the policy distinguish left and right support.

Training rewards low tilt and low stance motion. It penalizes large actions, missing mid-swing clearance and crossing the fall limits. The policy never receives the future push time. A four-step training episode is short. Testing 20 steps reveals whether small errors accumulate.

## Exercise

Open [the trial summaries](../../evidence/ai-walk/summary.csv). Compare classical feedback and seed 27 with zero impulse. How much did peak tilt improve? Did the model move farther?

**Solution.** Peak tilt fell from 0.0640212 rad to 0.05216517 rad. Dividing the difference by 0.0640212 gives 18.5%. Travel fell from 1.72853 m to 1.71954 m. The improvement was specific to balance. Speed and tracking deserve separate checks.

## Contact check

A script can finish a commanded cycle while a foot slides. The [evaluator](../../ai/walk_eval.py) measures stance displacement from the sole centre at step start. It also checks simultaneous swing clearance and load transfer, followed by a bilateral landing. The coloured floor marks in the [replay](../ai-walking.md) are visual guides. They have no collision geometry.
