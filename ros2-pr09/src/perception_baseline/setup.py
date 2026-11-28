from setuptools import setup

package_name = 'perception_baseline'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='vovan',
    maintainer_email='vovan@example.com',
    description='ПР09: базовый детектор красных областей и ROS-обёртка 2D/3D',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'perception_node = perception_baseline.perception_node:main',
        ],
    },
)
