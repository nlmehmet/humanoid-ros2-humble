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
        OpaqueFunction(function=spawn),
    ])


def spawn(context):
    options = {'leg': LaunchConfiguration('leg').perform(context)}
    share = Path(get_package_share_directory('joint_lab'))
    humanoid = LaunchConfiguration('humanoid').perform(context) == 'true'
    name = 'humanoid' if humanoid else 'swing'
    controller = 'body_controller' if humanoid else 'pitch_controller'
    path = share / 'urdf' / f'{name}.urdf.xacro'
    model = xacro.process_file(str(path), mappings=options).toxml()
    plugin_dir = str(Path(get_package_prefix('gz_ros2_control')) / 'lib')
    bridge = Node(package='ros_gz_bridge', executable='parameter_bridge',
                  arguments=['/world/empty/dynamic_pose/info@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V'])
    return [
        *([bridge] if humanoid else []),
        ExecuteProcess(cmd=['ign', 'gazebo', '-s', '-r', 'empty.sdf'],
                       additional_env={'IGN_GAZEBO_SYSTEM_PLUGIN_PATH': plugin_dir}),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': model}]),
        Node(package='ros_gz_sim', executable='create',
             arguments=['-topic', 'robot_description', '-name', name, '-z', '0.662' if humanoid else '0']),
        Node(package='controller_manager', executable='spawner',
             arguments=['joint_state_broadcaster', controller,
                        '--controller-manager-timeout', '40']),
    ]
