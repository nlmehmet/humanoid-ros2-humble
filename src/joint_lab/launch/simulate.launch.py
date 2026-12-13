from pathlib import Path

import xacro
from ament_index_python.packages import get_package_share_directory, get_package_prefix
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('leg', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('humanoid', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('sense', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('gui', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('effort', default_value='false', choices=['true', 'false']),
        OpaqueFunction(function=spawn),
    ])


def spawn(context):
    options = {'leg': LaunchConfiguration('leg').perform(context)}
    share = Path(get_package_share_directory('joint_lab'))
    humanoid = LaunchConfiguration('humanoid').perform(context) == 'true'
    options['sense'] = LaunchConfiguration('sense').perform(context)
    options['effort'] = LaunchConfiguration('effort').perform(context)
    effort = options['effort'] == 'true'
    if sum([effort, humanoid, options['leg'] == 'true']) > 1:
        raise ValueError('Choose one of effort, humanoid or leg')
    sense = options['sense'] == 'true'
    gui = LaunchConfiguration('gui').perform(context) == 'true'
    world = str(share / 'config/lab.sdf') if sense else 'empty.sdf'
    command = ['ign', 'gazebo', '-r', world] if gui else ['ign', 'gazebo', '-s', '-r', world]
    topics = ['/world/empty/dynamic_pose/info@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V']
    if sense:
        topics.append('/imu@sensor_msgs/msg/Imu[gz.msgs.IMU')
        topics.append("/world/empty/wrench@ros_gz_interfaces/msg/EntityWrench]gz.msgs.EntityWrench")
        for side in ('left', 'right'):
            prefix = f'/world/empty/model/humanoid/link/{side}_foot/sensor'
            topics.append(f'{prefix}/{side}_contact/contact@ros_gz_interfaces/msg/Contacts[gz.msgs.Contacts')
            topics.append(f'/{side}_ft@geometry_msgs/msg/WrenchStamped[gz.msgs.Wrench')
    name = "humanoid" if humanoid else "swing"
    controller = "body_controller" if humanoid else "pitch_controller"
    if effort:
        controller = 'torque_controller'
    path = share / "urdf" / f"{name}.urdf.xacro"
    model = xacro.process_file(str(path), mappings=options).toxml()
    plugin_dir = str(Path(get_package_prefix("gz_ros2_control")) / "lib")
    bridge = Node(package='ros_gz_bridge', executable='parameter_bridge',
                  arguments=topics)
    return [
        *([Node(package='rviz2', executable='rviz2',
                arguments=['-d', str(share / 'config/lab.rviz')])] if gui and humanoid else []),
        *([bridge] if humanoid else []),
        ExecuteProcess(cmd=command,
                       additional_env={'IGN_GAZEBO_SYSTEM_PLUGIN_PATH': plugin_dir}),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': model}]),
        Node(package='ros_gz_sim', executable='create',
             arguments=['-topic', 'robot_description', '-name', name, '-z', '0.662' if humanoid else '0']),
        Node(package='controller_manager', executable='spawner',
             arguments=['joint_state_broadcaster', controller,
                        '--controller-manager-timeout', '40']),
    ]
