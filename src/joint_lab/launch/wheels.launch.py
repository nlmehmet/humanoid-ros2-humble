"""Launch the mobile base in its own Fortress world."""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory, get_package_prefix
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction, Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true', choices=['true', 'false']),
        DeclareLaunchArgument('rviz', default_value='false', choices=['true', 'false']),
        OpaqueFunction(function=spawn),
    ])


def spawn(context):
    share = Path(get_package_share_directory('joint_lab'))
    gui = LaunchConfiguration('gui').perform(context) == 'true'
    rviz = LaunchConfiguration('rviz').perform(context) == 'true'
    urdf = xacro.process_file(str(share / 'urdf/humanoid.urdf.xacro'),
                              mappings={'wheels': 'true', 'sense': 'true'}).toxml()
    command = ['ign', 'gazebo', '-r', str(share / 'config/wheels.sdf')]
    library = Path(get_package_prefix('joint_lab')) / 'lib'
    bridge = []
    if not gui:
        command.append('-s')
    else:
        # Use the installed Fortress plugins, with a closer initial camera.
        defaults = sorted(Path('/usr/share/ignition').glob('ignition-gazebo6*/gui/gui.config'))
        if defaults:
            import re
            from tempfile import NamedTemporaryFile
            config = re.sub(r'<camera_pose>.*?</camera_pose>',
                            '<camera_pose>1.47 -1.95 1.06 0 0.21 2.11</camera_pose>',
                            defaults[-1].read_text().replace('show_again="true"', 'show_again="false"'))
            if (library / 'libWheelKeys.so').is_file():
                config += '\n' + (share / 'config/wheel_keys.config').read_text()
                bridge.append('/wheels/intent@std_msgs/msg/Int32[gz.msgs.Int32')
            with NamedTemporaryFile('w', suffix='.config', dir=Path.cwd(), delete=False) as f:
                f.write(config)
            command += ['--gui-config', f.name]
    plugin_dir = str(Path(get_package_prefix('gz_ros2_control')) / 'lib')
    return [
        ExecuteProcess(cmd=command, on_exit=[Shutdown(reason='Gazebo exited')],
                       additional_env={'IGN_GAZEBO_SYSTEM_PLUGIN_PATH': plugin_dir,
                                       'IGN_GUI_PLUGIN_PATH': str(library)}),
        Node(package='ros_gz_bridge', executable='parameter_bridge', arguments=[
            *bridge,
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/imu@sensor_msgs/msg/Imu[gz.msgs.IMU',
            '/world/empty/dynamic_pose/info@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V']),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': urdf, 'use_sim_time': True}]),
        Node(package='ros_gz_sim', executable='create',
             arguments=['-topic', 'robot_description', '-name', 'wheeled', '-z', '0.002']),
        Node(package='controller_manager', executable='spawner',
             arguments=['joint_state_broadcaster', 'upper_controller', 'drive',
                        '--controller-manager-timeout', '50']),
        *([Node(package='rviz2', executable='rviz2',
                parameters=[{'use_sim_time': True}],
                arguments=['-d', str(share / 'config/lab.rviz')])] if rviz else []),
    ]
