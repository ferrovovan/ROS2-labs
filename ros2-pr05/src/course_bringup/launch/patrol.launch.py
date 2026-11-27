"""Bringup launch: patrol system in a namespace with optional MCAP recording."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node


def generate_launch_description():
    """Build the launch description with namespace/QoS/record arguments."""
    namespace = LaunchConfiguration('namespace')
    record = LaunchConfiguration('record')
    bag_dir = LaunchConfiguration('bag_dir')
    reliability = LaunchConfiguration('subscriber_reliability')

    return LaunchDescription([
        DeclareLaunchArgument('namespace', default_value='robot_a'),
        DeclareLaunchArgument('record', default_value='false'),
        DeclareLaunchArgument('bag_dir',
                              default_value='/work/ros2-pr05/evidence/pr05/bag'),
        DeclareLaunchArgument('subscriber_reliability',
                              default_value='reliable'),
        Node(
            package='patrol',
            executable='pose_relay',
            name='pose_relay',
            namespace=namespace,
            output='screen',
        ),
        Node(
            package='patrol',
            executable='pose_sink',
            name='pose_sink',
            namespace=namespace,
            parameters=[{'reliability': reliability}],
            output='screen',
        ),
        Node(
            package='patrol',
            executable='patrol',
            name='patrol',
            namespace=namespace,
            remappings=[('cmd_vel', '/turtle1/cmd_vel')],
            output='screen',
        ),
        ExecuteProcess(
            cmd=['ros2', 'bag', 'record', '-s', 'mcap', '-o', bag_dir,
                 PythonExpression(['"/', namespace, '/sensor_pose"'])],
            condition=IfCondition(record),
            output='screen',
        ),
    ])
