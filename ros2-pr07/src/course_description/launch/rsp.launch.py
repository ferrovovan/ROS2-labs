"""Launch robot_state_publisher with the xacro-processed robot description."""
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.substitutions import Command, FindExecutable, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    """Start robot_state_publisher for the course_ackermann model."""
    xacro_file = PathJoinSubstitution([
        FindPackageShare('course_description'), 'urdf', 'vehicle.urdf.xacro'])
    robot_description_content = Command(
        [FindExecutable(name='xacro'), ' ', xacro_file])
    return LaunchDescription([
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            output='screen',
            parameters=[{
                'robot_description': ParameterValue(
                    robot_description_content, value_type=str),
            }],
        ),
    ])
