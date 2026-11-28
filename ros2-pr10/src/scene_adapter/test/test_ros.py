"""ROS-тесты ПР10: живая нода публикует /perception/scene; кэш-ключ ноды.

Реальный сгенерированный SceneDescription.msg + реальный DDS в одном процессе.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest
import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from robotics_course_interfaces.msg import SceneDescription

WS = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scene_adapter'))

from scene_adapter.mapping import to_json  # noqa: E402
from scene_adapter.scene_adapter_node import SceneAdapterNode  # noqa: E402

SCHEMA = str(WS / 'contracts/scene-description-v1.schema.json')
PROMPT = str(WS / 'data/prompt.txt')
GENERATION = str(WS / 'config/generation.json')


@pytest.fixture()
def rcl():
    if not rclpy.ok():
        rclpy.init()
    yield
    #Shutdown — на совести процесса-хоста pytest; повторный init защищён rclpy.ok()


class Subscriber(Node):
    def __init__(self) -> None:
        super().__init__('scene_subscriber')
        self.messages: list = []
        self.create_subscription(SceneDescription, '/perception/scene',
                                 lambda m: self.messages.append(m), 10)


def spin_for(executor, node_pair, seconds=2.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        executor.spin_once(timeout_sec=0.05)


def make_node(executor, mode="mock", fixture=None, cache_dir=None, **kw):
    node = SceneAdapterNode(mode=mode, cache_dir=cache_dir,
                            schema_path=SCHEMA,
                            fixture_path=str(fixture or (WS / 'fixtures/vlm/scene-clear.json')),
                            **kw)
    node.set_parameters([
        rclpy.parameter.Parameter('prompt_path', value=PROMPT),
        rclpy.parameter.Parameter('generation_config', value=GENERATION),
    ])
    executor.add_node(node)
    return node


def test_mock_valid_publishes_full_message(rcl):
    executor = SingleThreadedExecutor()
    node = make_node(executor, now_s_override=0.1)
    sub = Subscriber()
    executor.add_node(sub)
    spin_for(executor, (node, sub))
    assert sub.messages, 'нет ни одного /perception/scene'
    msg = sub.messages[-1]
    assert msg.status == SceneDescription.STATUS_VALID
    assert msg.status_reason == ''
    assert msg.traffic_light == SceneDescription.LIGHT_GREEN
    assert msg.direction_sign == SceneDescription.SIGN_STRAIGHT
    assert msg.has_stop_line and abs(msg.stop_line_distance_m - 2.4) < 1e-6
    assert not msg.has_obstacle and msg.obstacle_distance_m == 0.0
    assert msg.header.frame_id == 'base_link'
    assert (msg.header.stamp.sec, msg.header.stamp.nanosec) == (0, 0)
    assert msg.source == 'mock'
    # round-trip через реальный тип
    back = to_json(msg)
    assert back['traffic_light'] == 'green'
    assert back['obstacle_distance_m'] is None
    assert abs(back['confidence'] - 0.91) < 1e-6
    executor.shutdown()
    node.destroy_node()
    sub.destroy_node()


@pytest.mark.parametrize('fixture, now_s, reason', [
    ('scene-low-confidence.json', 0.1, 'low_confidence'),
    ('scene-stale.json', 2.0, 'stale_input'),
    ('scene-extra-command.json', 0.1, 'invalid_schema'),
])
def test_mock_unknown_published_with_reason(rcl, fixture, now_s, reason):
    executor = SingleThreadedExecutor()
    node = make_node(executor, fixture=WS / 'fixtures/vlm' / fixture,
                     now_s_override=now_s)
    sub = Subscriber()
    executor.add_node(sub)
    spin_for(executor, (node, sub))
    assert sub.messages
    msg = sub.messages[-1]
    assert msg.status == SceneDescription.STATUS_UNKNOWN
    assert msg.status_reason == reason
    assert msg.traffic_light == SceneDescription.LIGHT_UNKNOWN
    assert msg.confidence == 0.0
    assert not msg.has_stop_line and not msg.has_turn and not msg.has_obstacle
    # метка/frame исходного наблюдения сохранены
    assert msg.header.frame_id == 'base_link'
    expected = {'scene-stale.json': 1, }.get(fixture, 0)
    assert msg.header.stamp.sec == expected
    executor.shutdown()
    node.destroy_node()
    sub.destroy_node()


def test_cache_hit_does_not_call_backend(rcl, tmp_path):
    calls = []

    def backend():
        calls.append(1)
        return (WS / 'fixtures/vlm/scene-clear.json').read_text(encoding='utf-8')

    executor = SingleThreadedExecutor()
    node1 = make_node(executor, mode='cache', backend=backend, now_s_override=0.1,
                      cache_dir=str(tmp_path))
    sub = Subscriber()
    executor.add_node(sub)
    spin_for(executor, (node1, sub), 1.5)
    assert len(calls) == 1 and sub.messages
    assert sub.messages[-1].source == 'mock'  # miss: ответ бэкенда ещё не из кэша

    node2 = make_node(executor, mode='cache', backend=backend, now_s_override=0.1,
                      cache_dir=str(tmp_path))
    before = len(sub.messages)
    spin_for(executor, (node2, sub), 1.5)
    assert len(calls) == 1            # hit: backend не вызывался
    assert len(sub.messages) > before
    assert sub.messages[-1].source == 'cache'
    executor.shutdown()
    node1.destroy_node()
    node2.destroy_node()
    sub.destroy_node()


def test_cache_key_changes_per_component_at_node_level(rcl, tmp_path):
    executor = SingleThreadedExecutor()
    node = make_node(executor, mode='cache', now_s_override=0.1,
                     cache_dir=str(tmp_path))
    base = node.cache_key()

    def with_param(name, value):
        node.set_parameters([rclpy.parameter.Parameter(name, value=value)])
        k = node.cache_key()
        node.set_parameters([rclpy.parameter.Parameter(name, value=(
            PROMPT if name == 'prompt_path' else
            GENERATION if name == 'generation_config' else 'unconfigured'))])
        return k

    assert with_param('model_id', 'another-model') != base
    # изображение (fixture) — другой файл → другой sha256
    other = tmp_path / 'other.json'
    other.write_text((WS / 'fixtures/vlm/scene-clear.json').read_text(encoding='utf-8')
                     .replace('0.04', '0.05'), encoding='utf-8')
    node.fixture_path = str(other)
    assert node.cache_key() != base
    node.fixture_path = str(WS / 'fixtures/vlm/scene-clear.json')
    # prompt — другой файл
    alt_prompt = tmp_path / 'prompt2.txt'
    alt_prompt.write_text('другой промпт', encoding='utf-8')
    assert with_param('prompt_path', str(alt_prompt)) != base
    # generation config — другой файл
    alt_gen = tmp_path / 'gen2.json'
    alt_gen.write_text('{"temperature": 0.9, "max_tokens": 256, "seed": 7}', encoding='utf-8')
    assert with_param('generation_config', str(alt_gen)) != base
    executor.shutdown()
    node.destroy_node()
