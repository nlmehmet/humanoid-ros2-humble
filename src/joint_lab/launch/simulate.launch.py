from pathlib import Path

import xacro
from ament_index_python.packages import get_package_share_directory, get_package_prefix
from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node


def generate_launch_description():
    share = Path(get_package_share_directory('joint_lab'))
    model = xacro.process_file(str(share / 'urdf/swing.urdf.xacro')).toxml()
    plugin_dir = str(Path(get_package_prefix('gz_ros2_control')) / 'lib')
    return LaunchDescription([
        ExecuteProcess(cmd=['ign', 'gazebo', '-s', '-r', 'empty.sdf'],
                       additional_env={'IGN_GAZEBO_SYSTEM_PLUGIN_PATH': plugin_dir}),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': model}]),
        Node(package='ros_gz_sim', executable='create',
             arguments=['-topic', 'robot_description', '-name', 'swing']),
        Node(package='controller_manager', executable='spawner',
             arguments=['joint_state_broadcaster', 'pitch_controller',
                        '--controller-manager-timeout', '40']),
    ])
