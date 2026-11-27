"""Единый запуск симуляции ПР07: Gazebo-сервер + rsp + один bridge + адаптеры.

headless:=true -> `ign gazebo -s -r --headless-rendering` (OGRE2/EGL, без
X-сервера и без GUI-клиента). Путь к моделям добавляется в env дочерних
процессов launch без затирания уже заданных GZ_SIM_RESOURCE_PATH.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction, SetEnvironmentVariable
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def _resource_env(context, *args, **kwargs):
    """Дополнить пути ресурсов Gazebo и headless EGL без X-сервера."""
    models = os.path.join(get_package_share_directory('course_simulation'), 'models')
    actions = []
    for var in ('GZ_SIM_RESOURCE_PATH', 'IGN_GAZEBO_RESOURCE_PATH'):
        current = os.environ.get(var, '')
        merged = models + (':' + current if current else '')
        actions.append(SetEnvironmentVariable(var, merged))
    if not os.environ.get('DISPLAY'):
        actions.append(SetEnvironmentVariable('EGL_PLATFORM', 'surfaceless'))
    return actions


def generate_launch_description():
    """Gazebo server + robot_state_publisher + ros_gz bridge + два адаптера."""
    share = FindPackageShare('course_simulation')
    world = LaunchConfiguration('world')
    bridge_config = LaunchConfiguration('bridge_config')
    headless = LaunchConfiguration('headless')

    def _gz(context, *args, **kwargs):
        """Собрать аргументы ign gazebo по факту headless (Humble: ExecuteProcess)."""
        is_headless = headless.perform(context).lower() in ('true', '1')
        args = ['ign', 'gazebo', '-r', '-v4']
        if is_headless:
            args += ['-s', '--headless-rendering']
        args.append(world.perform(context))
        return [ExecuteProcess(cmd=args, name='gz_server', output='screen')]

    xacro_file = PathJoinSubstitution([
        FindPackageShare('course_description'), 'urdf', 'vehicle.urdf.xacro'])
    robot_description = Command([FindExecutable(name='xacro'), ' ', xacro_file])

    rsp = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': ParameterValue(robot_description, value_type=str),
            'use_sim_time': True,
        }],
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='ros_gz_bridge',
        output='screen',
        # qos_profile из YAML в Humble 0.244 не применяется; сенсорный профиль
        # (best effort, keep last) задаём через rclcpp qos_overrides.
        parameters=[
            {'config_file': bridge_config, 'use_sim_time': True},
            PathJoinSubstitution([share, 'config', 'bridge-qos.yaml']),
        ],
    )

    # vehicle_ns демонстрирует: namespace нод НЕ меняет абсолютные имена
    # bridge YAML и SDF — контрактные /vehicle/... и /clock остаются как есть.
    vehicle_ns = LaunchConfiguration('vehicle_ns')

    ackermann_adapter = Node(
        package='course_simulation',
        executable='ackermann_gz_adapter',
        namespace=vehicle_ns,
        output='screen',
        parameters=[{'use_sim_time': True}],
    )

    odom_adapter = Node(
        package='course_simulation',
        executable='odom_adapter',
        namespace=vehicle_ns,
        output='screen',
        parameters=[{'use_sim_time': True}],
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=PathJoinSubstitution([share, 'worlds', 'mcity-minimal.sdf'])),
        DeclareLaunchArgument(
            'bridge_config',
            default_value=PathJoinSubstitution([share, 'config', 'bridge.yaml'])),
        DeclareLaunchArgument('headless', default_value='true'),
        DeclareLaunchArgument('vehicle_ns', default_value=''),
        OpaqueFunction(function=_resource_env),
        OpaqueFunction(function=_gz),
        rsp,
        bridge,
        ackermann_adapter,
        odom_adapter,
    ])
