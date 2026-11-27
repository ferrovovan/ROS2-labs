from glob import glob

from setuptools import find_packages, setup

package_name = 'course_simulation'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/worlds', glob('worlds/*.sdf')),
        ('share/' + package_name + '/models/course_ackermann',
            glob('models/course_ackermann/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='vovan',
    maintainer_email='vovan@nsu.local',
    description='Headless Gazebo simulation, ros_gz bridge and adapters (PR07)',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'ackermann_gz_adapter = course_simulation.ackermann_gz_adapter:main',
            'odom_adapter = course_simulation.odom_adapter:main',
            'drive_source = course_simulation.drive_source:main',
        ],
    },
)
