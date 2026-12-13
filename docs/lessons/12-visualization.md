# 12 · Compare Gazebo, RViz and the recorded signals

Gazebo integrates dynamics and renders a world camera. RViz reconstructs link transforms from the robot description and JointState stream. The RViz configuration uses the torso as its fixed frame. Expect the floor-relative motion in Gazebo and a body-relative view in RViz. The ROS pose bridge publishes a separate stream for analysis. It does not broadcast a world-to-torso TF transform.

```text
Fortress → world camera
         → model and link poses → experiment → CSV → plots
encoders → robot_state_publisher → TF → RViz RobotModel
```

## Local demonstration

Use Linux amd64 Ubuntu 22.04 with ROS 2 Humble Desktop Full, Fortress, the control packages in the Dockerfile, colcon and Python SciPy installed. For the release walk see [the handoff](../handoff.md). This shorter exercise runs the ten-step regression on the same release. Run in a new directory on a graphical machine. This demonstration has been prepared and requires visual verification.

Terminal A

```bash
git clone https://github.com/nlmehmet/humanoid-ros2-humble.git humanoid-demo
cd humanoid-demo
git switch --detach v0.1.0
source /opt/ros/humble/setup.bash
scripts/build
source install/setup.bash
export ROS_LOCALHOST_ONLY=1
ros2 launch joint_lab simulate.launch.py humanoid:=true sense:=true gui:=true
```

Terminal B, from the same parent directory after body_controller activates

```bash
cd humanoid-demo
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_LOCALHOST_ONLY=1
timeout 360 python3 scripts/experiment.py gait
python3 scripts/plot.py gait.csv gait.png
```

The plot needs Matplotlib. Start a fresh launch for each run. Ctrl+C in terminal A ends the demonstration. Use `scripts/validate` from the repository root for the containerized headless suite after `scripts/install` or with the retained image.

## Reading the figure

![Sampled knee, COM, estimated loads and orientation](../gait.png)

The right knee should show five flexion peaks in ten alternating steps. A flat or nearly flat command error can coexist with a pressure spike. A 1 mrad rotation is 0.0573 degrees. The scale matters when reading the last panel. The COM velocity estimate is filtered and the contact forces are estimates at control-loop sampling times. Short force impulses may fall between samples.

**Exercise.** Pick one right swing. Check that the right vertical load falls as the knee flexes, the left load rises and the lateral COM shifts left. Would a body-relative RViz camera reveal stance slip by itself? Explain which world transform is missing.
