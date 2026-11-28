from setuptools import setup

package_name = 'scene_adapter'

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
    description='ПР10: адаптер VLM → SceneDescription v1 (mock/cache/live, abstain, ключ кэша)',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'scene_adapter = scene_adapter.scene_adapter_node:main',
        ],
    },
)
