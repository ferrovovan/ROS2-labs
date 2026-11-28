"""Тест конфигурации AMCL: обязательные поля контракта ПР08."""

from pathlib import Path

import yaml

CONFIG = Path(__file__).parents[1] / 'config' / 'amcl.yaml'


def load():
    """Читает amcl.yaml как словарь yaml."""
    with CONFIG.open(encoding='utf-8') as stream:
        return yaml.safe_load(stream)


def test_frames_per_contract():
    params = load()['amcl']['ros__parameters']
    assert params['base_frame_id'] == 'base_link'
    assert params['odom_frame_id'] == 'odom'
    assert params['global_frame_id'] == 'map'


def test_scan_topic_and_sim_time():
    params = load()['amcl']['ros__parameters']
    assert params['scan_topic'] == '/vehicle/scan'
    assert params['use_sim_time'] is True
    assert params['tf_broadcast'] is True


def test_initial_pose_zero():
    params = load()['amcl']['ros__parameters']
    pose = params['initial_pose']
    assert params['set_initial_pose'] is True
    assert pose['x'] == 0.0
    assert pose['y'] == 0.0
    assert pose['yaw'] == 0.0


def test_all_nodes_use_sim_time():
    doc = load()
    for node in ('amcl', 'map_server', 'lifecycle_manager_localization'):
        assert doc[node]['ros__parameters']['use_sim_time'] is True
