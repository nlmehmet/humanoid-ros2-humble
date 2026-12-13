# Cloud handoff and local review · v0.1.0

The [engineering report](release.md) describes the simulation envelope. Use the [study guide](study.md) to work through the experiments. GitHub is the source of record. Local GUI inspection and cleanup remain pending.

## Rebuild on a Linux amd64 Docker host

Use a fresh directory. Check the printed commit against the tag on the [release page](https://github.com/nlmehmet/humanoid-ros2-humble/releases/tag/v0.1.0). The Dockerfile pins the OSRF digest and four Humble package builds. Ubuntu and ROS archive availability and transitive dependencies remain external. See [network checks](lessons/humble-control.md) if APT fails. The test container runs with external networking disabled.

```bash
git clone --branch v0.1.0 --single-branch https://github.com/nlmehmet/humanoid-ros2-humble.git humanoid-release
cd humanoid-release
git rev-parse HEAD
git status --short
scripts/install
scripts/validate
```

Validation runs analytical IK, geometry and timing tests, pitch joint, leg, free biped, effort rig, baseline pushes and gait, timed routine and continuous walk. For a single headless walk after building the image, stream a clean copy into an isolated container.

```bash
set -eo pipefail
git archive HEAD scripts src | docker run --init --rm -i --network none humanoid-ros2-humble:dev bash -ec '
mkdir /lab
cd /lab
tar xf -
scripts/build
scripts/test continuous'
```

## Repeat the qualification campaign

Use a new name for every batch. Keep the container for inspection. The campaign returns nonzero if **any** case fails, including deliberately challenging pushes. Inspect each exit and log before interpreting the experiment. Only publish reviewed numeric outputs. Allow sufficient disk space for a Docker writable layer.

```bash
set -eo pipefail
name=humanoid-qualification-01
git archive HEAD scripts src | docker run --init --name "$name" --network none -i humanoid-ros2-humble:dev bash -ec '
mkdir /lab
cd /lab
tar xf -
scripts/build
timeout 4500 scripts/campaign /results' || echo "Inspect individual exit codes"
docker cp "$name":/results ./campaign-output
python3 scripts/archive.py campaign-output reviewed-results
python3 scripts/replay.py reviewed-results transfers.csv
```

To study existing evidence without ROS, use Python 3 with NumPy and Matplotlib (3.6+). The archive includes gzip CSV tables readable directly by NumPy.

```bash
python3 scripts/replay.py evidence/ac166fe replayed.csv
python3 scripts/plot.py evidence/ac166fe/continuous-1.csv.gz replayed.png
```

## Graphical review on the owner's computer

Only proceed on an already prepared graphical Ubuntu 22.04 amd64 machine with Humble Desktop Full, Fortress, colcon, SciPy, the packages pinned in the [Dockerfile](../Dockerfile) and the runtime dependencies in [package.xml](../src/joint_lab/package.xml). If the local machine lacks these, review installation separately. Do not connect to a cloud ROS graph. Allocate a new checkout. Use a fresh simulator per demo.

Terminal A

```bash
git clone --branch v0.1.0 --single-branch https://github.com/nlmehmet/humanoid-ros2-humble.git humanoid-gui
cd humanoid-gui
git rev-parse HEAD
source /opt/ros/humble/setup.bash
scripts/build
source install/setup.bash
export ROS_LOCALHOST_ONLY=1
ros2 launch joint_lab simulate.launch.py humanoid:=true sense:=true gui:=true
```

Terminal B from the same parent directory after the controller spawners finish

```bash
cd humanoid-gui
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_LOCALHOST_ONLY=1
ros2 control list_controllers
timeout 360 python3 -u scripts/qualification.py continuous
```

- [ ] Confirm the tag, active body controller and joint state broadcaster. Start with a standing torso at about 0.66 m.
- [ ] In Gazebo watch the bend, right foot first, alternating swings, forward motion and final catch-up. Compare shadows and floor contact with measured sole heights.
- [ ] In RViz inspect articulation, axes and missing TF errors. The fixed torso frame hides global drift. See [lesson 12](lessons/12-visualization.md).
- [ ] Compare travel, error, slip and timing against the report. Record differences and preserve trial.csv and support.csv before any rerun. A slow GUI can affect callback timing. Stop the launch with Ctrl+C.
- [ ] Record owner sign-off separately. A headless run cannot verify rendering.

## Approval-only cleanup

1. Inventory local workspaces, unpushed branches, untracked work, bags, generated logs, containers, volumes and image digests read-only. Identify shared items and exclude them.
2. Verify the tag in a second clean clone, required assets, evidence and ability to rebuild. Back up unique local work and test the backup. Keep the known working image if packages become unavailable.
3. Present exact proposed paths and container identifiers, expected space savings and rollback steps to the owner. Wait for explicit itemized approval before any deletion. Avoid blanket prune operations. No cleanup or system changes are authorized by this checklist.

## Ownership

No project-wide license grant is included. The package has a Proprietary field and a placeholder maintainer. The owner must choose license terms and public maintainer details before broader redistribution or package publication. The release includes project sources and numeric simulation evidence. Dependency licenses remain with their respective projects.
