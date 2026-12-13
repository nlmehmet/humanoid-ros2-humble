# Headless ROS 2 Humble control check

Run from the repository root with Linux amd64 Docker and Bash. The OSRF image supplies Ubuntu 22.04, ROS 2 Humble and Gazebo Fortress. The package versions come from the signed Jammy archive at build time. The base image digest is pinned.

## Build

Allow Docker Hub, archive.ubuntu.com, security.ubuntu.com and packages.ros.org through the build network. Check the ROS index with the same protocol APT uses.

```bash
curl -fsS -o /dev/null -w '%{http_code}\n' http://packages.ros.org/ros2/ubuntu/dists/jammy/InRelease
docker build --progress plain -t humanoid-ros2-humble:dev - <<'DOCKERFILE'
FROM osrf/ros@sha256:592f97da6b871a438fdb97f86b422ab9f80657e80efa7b98d258894738c8a0c0
RUN apt-get -o APT::Update::Error-Mode=any update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ros-humble-ros2-control \
        ros-humble-gz-ros2-control \
        ros-humble-gz-ros2-control-demos \
    && rm -rf /var/lib/apt/lists/*
DOCKERFILE
```

## Verify motion

The upstream position demo uses a prismatic joint. Its position is in metres. The check waits for both controllers, reads the initial position from `/joint_states`, commands a 0.30 m increase and then returns to the initial position. Each leg must include an intermediate reading, over 0.25 m of measured travel and ten consecutive readings within 0.001 m of its target. The first qualifying reading ends each leg.

```bash
docker run --rm --network none -e ROS_LOCALHOST_ONLY=1 -i humanoid-ros2-humble:dev timeout 240s bash -s <<'CART'
set -eo pipefail
source /opt/ros/humble/setup.bash
dpkg-query -W ros-humble-{ros2-control,gz-ros2-control,gz-ros2-control-demos,joint-trajectory-controller}
ign gazebo --versions
ros2 launch gz_ros2_control_demos cart_example_position.launch.py gz_args:=-s >/tmp/demo.log 2>&1 &
demo=$!
trap 'kill -INT "$demo" || true; tail -40 /tmp/demo.log' EXIT
timeout 90s python3 - <<'PY'
import time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
rclpy.init()
node = rclpy.create_node('verify_cart')
from controller_manager_msgs.srv import ListControllers

client = node.create_client(ListControllers, '/controller_manager/list_controllers')
if not client.wait_for_service(timeout_sec=40):
    raise RuntimeError('Controller manager unavailable')
required = {'joint_state_broadcaster', 'joint_trajectory_controller'}
for attempt in range(30):
    future = client.call_async(ListControllers.Request())
    rclpy.spin_until_future_complete(node, future, timeout_sec=3)
    if future.done():
        active = {c.name for c in future.result().controller if c.state == 'active'}
        if required <= active:
            print('Active', sorted(active), flush=True)
            break
    time.sleep(0.5)
else:
    raise RuntimeError('Controllers failed to activate')

samples = []
def observe(msg):
    if 'slider_to_cart' in msg.name:
        samples.append(msg.position[msg.name.index('slider_to_cart')])
node.create_subscription(JointState, '/joint_states', observe, qos_profile_sensor_data)
pub = node.create_publisher(JointTrajectory, '/joint_trajectory_controller/joint_trajectory', 10)
while not samples or not pub.get_subscription_count():
    rclpy.spin_once(node, timeout_sec=0.2)
print('Initial position (m)', samples[-1], flush=True)
initial = samples[-1]
for target in [initial + 0.3, initial]:
    start = samples[-1]
    point = JointTrajectoryPoint(positions=[target])
    point.time_from_start.sec = 2
    pub.publish(JointTrajectory(joint_names=['slider_to_cart'], points=[point]))
    samples.clear()
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.1)
        if len(samples) < 10 or any(abs(x - target) > 0.001 for x in samples[-10:]):
            continue
        if abs(samples[-1] - start) > 0.25 and any(0.08 < abs(x - start) < 0.22 for x in samples):
            midpoint = min(samples, key=lambda x: abs(x - (start + target) / 2))
            print('Target, measured (m), samples', target, samples[-1], len(samples),
                  'midpoint', midpoint, flush=True)
            break
    else:
        raise RuntimeError((target, samples[-5:]))
PY
CART
```

## Cloud run on 2026-12-13

Source revision `5af833bed2b42897304390cf3f799a6ac1f54aa2`. The earlier HTTP 403 occurred while the restricted egress list omitted packages.ros.org. After the saved rule took effect, both HTTP and HTTPS returned 200 for the Jammy InRelease file. Docker APT retrieved the signed release and amd64 package index.

The Docker build and final headless test both exited 0. Gazebo Fortress 6.18.0 ran with ros2_control 2.54.4, gz_ros2_control and demos 0.7.21, and joint_trajectory_controller 2.54.1. The controller manager reported both required controllers active. The initial slider position was 1.000000 m.

| Leg | Target (m) | Intermediate (m) | Measured endpoint (m) | Samples |
| --- | ---: | ---: | ---: | ---: |
| Out | 1.300000 | 1.150000 | 1.299619 | 2004 |
| Return | 1.000000 | 1.149861 | 1.000381 | 2002 |

An earlier readiness loop exited 1. A separate invocation of `ros2 control list_controllers` raised an XML-RPC `!rclpy.ok()` fault. The final run queried the controller manager service directly in a fresh container. This verifies the upstream simulated cart. Humanoid joint dynamics and physical hardware remain untested.
