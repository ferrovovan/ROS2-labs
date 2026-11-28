"""ПР08: запуск map_server + AMCL + lifecycle manager для записи ПР07.

map — обязательный абсолютный путь к map.yaml; params_file — профиль AMCL
(эталонный config/amcl.yaml либо копия с дефектом для стадии «Сломать»).
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('localization_case')
    default_params = os.path.join(pkg_share, 'config', 'amcl.yaml')

    map_arg = DeclareLaunchArgument(
        'map',
        description='Абсолютный путь к map.yaml из course kit',
    )
    params_arg = DeclareLaunchArgument(
        'params_file',
        default_value=default_params,
        description='Профиль AMCL (amcl.yaml или его дефектная копия)',
    )

    map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[
            LaunchConfiguration('params_file'),
            {'yaml_filename': LaunchConfiguration('map')},
        ],
    )
    amcl = Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        # Обязательный amcl.yaml не правим; два отличия от «голого» профиля
        # диктует replay-сценарий ПР07 (проверено живыми прогонами):
        #  * transform_tolerance: профильные 0.2 с MessageFilter AMCL'я
        #    отсекает все сканы при RTF~0.5 (сканы отстают от tf) — фильтр
        #    не обновляется ни разу; расширяем окно до 2.0 с;
        #  *odom_topic: AMCL Humble читает одометрию из tf2, но у подписки
        #    остаётся относительный 'odom'; в записи она на /vehicle/odom.
        parameters=[
            LaunchConfiguration('params_file'),
            {'odom_topic': '/vehicle/odom'},
            {'transform_tolerance': 2.0},
        ],
        remappings=[
            ('odom', '/vehicle/odom'),
        ],
    )
    lifecycle_manager = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_localization',
        output='screen',
        parameters=[LaunchConfiguration('params_file')],
    )

    return LaunchDescription([map_arg, params_arg, map_server, amcl, lifecycle_manager])
