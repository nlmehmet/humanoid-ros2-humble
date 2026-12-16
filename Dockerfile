FROM osrf/ros@sha256:592f97da6b871a438fdb97f86b422ab9f80657e80efa7b98d258894738c8a0c0
RUN apt-get -o APT::Update::Error-Mode=any update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ros-humble-ros2-control=2.54.4-1jammy.20261110.132950 \
    ros-humble-gz-ros2-control=0.7.21-1jammy.20261110.120209 \
    ros-humble-gz-ros2-control-demos=0.7.21-1jammy.20261110.133403 \
    ros-humble-diff-drive-controller=2.54.1-1jammy.20261110.120107 \
    ros-humble-joint-trajectory-controller=2.54.1-1jammy.20261110.120319
