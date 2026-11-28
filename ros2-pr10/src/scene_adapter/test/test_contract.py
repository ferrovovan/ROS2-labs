"""Тесты ядра адаптера ПР10: схема, abstain, round-trip, ключ кэша. Без сети."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

WS = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scene_adapter'))

import mapping  # noqa: E402
from contract import (  # noqa: E402
    CacheStore, adapt_raw, build_cache_key, canonical_json, fetch_with_cache,
    load_schema, sha256_file)

FIXTURES = WS / 'fixtures' / 'vlm'
SCHEMA = load_schema(WS / 'contracts' / 'scene-description-v1.schema.json')
THRESHOLD, MAX_AGE = 0.5, 0.25


def raw(name: str) -> str:
    return (FIXTURES / name).read_text(encoding='utf-8')


def scene(name: str) -> dict:
    return json.loads(raw(name))


# ---------- 1. четыре fixtures, ожидаемые причины из README комплекта ----------

@pytest.mark.parametrize('name, now_s, status, reason', [
    ('scene-clear.json', 0.1, 'valid', ''),
    ('scene-low-confidence.json', 0.1, 'unknown', 'low_confidence'),
    ('scene-stale.json', 2.0, 'unknown', 'stale_input'),
    ('scene-extra-command.json', 0.1, 'unknown', 'invalid_schema'),
])
def test_fixtures_abstain(name, now_s, status, reason):
    out = adapt_raw(raw(name), now_s, THRESHOLD, MAX_AGE, SCHEMA)
    assert out['status'] == status
    assert out['status_reason'] == reason
    if status == 'unknown':
        # канонический unknown: метка/frame сохранены, метрики обнулены
        source = scene(name)
        assert out['stamp_s'] == source['stamp_s']
        assert out['frame_id'] == source['frame_id']
        assert out['traffic_light'] == 'unknown'
        assert out['direction_sign'] == 'unknown'
        assert out['stop_line_distance_m'] is None
        assert out['turn_distance_m'] is None
        assert out['obstacle_distance_m'] is None
        assert out['confidence'] == 0


def test_fixture_schema_copies_match_kit():
    """Копии фикстур идентичны комплекту (SHA-256)."""
    kit = WS.parent / '.course-kit/v1/fixtures/vlm'
    for name in ('scene-clear.json', 'scene-extra-command.json',
                 'scene-low-confidence.json', 'scene-stale.json'):
        assert sha256_file(FIXTURES / name) == sha256_file(kit / name)


# ---------- 2. правила схемы ----------

def test_drive_field_rejects_whole_response():
    bad = json.loads(raw('scene-clear.json'))
    bad['drive'] = {'speed_mps': 1.0}
    out = adapt_raw(json.dumps(bad), 0.1, THRESHOLD, MAX_AGE, SCHEMA)
    assert (out['status'], out['status_reason']) == ('unknown', 'invalid_schema')


@pytest.mark.parametrize('mutate', [
    lambda d: d.update(version=2),                      # не const 1
    lambda d: d.update(confidence=1.5),                 # вне [0,1]
    lambda d: d.update(traffic_light='blinking'),       # неизвестный enum
    lambda d: d.update(stop_line_distance_m=-1.0),      # отрицательное расстояние
    lambda d: d.update(frame_id=''),                    # пустой frame
    lambda d: d.pop('lane_offset_m'),                   # отсутствующее обязательное
    lambda d: d.update(status='valid', status_reason='stale_input'),  # valid с причиной
])
def test_schema_violations_become_invalid_schema(mutate):
    bad = json.loads(raw('scene-clear.json'))
    mutate(bad)
    out = adapt_raw(json.dumps(bad), 0.1, THRESHOLD, MAX_AGE, SCHEMA)
    assert (out['status'], out['status_reason']) == ('unknown', 'invalid_schema')


def test_boundary_age_exactly_max_is_fresh():
    d = json.loads(raw('scene-clear.json'))  # stamp_s=0.0
    fresh = adapt_raw(json.dumps(d), 0.25, THRESHOLD, MAX_AGE, SCHEMA)  # age == max
    assert fresh['status'] == 'valid'
    stale = adapt_raw(json.dumps(d), 0.26, THRESHOLD, MAX_AGE, SCHEMA)
    assert stale['status_reason'] == 'stale_input'


def test_boundary_confidence_exactly_threshold_is_confident():
    d = json.loads(raw('scene-clear.json'))
    d['confidence'] = THRESHOLD
    assert adapt_raw(json.dumps(d), 0.1, THRESHOLD, MAX_AGE, SCHEMA)['status'] == 'valid'
    d['confidence'] = THRESHOLD - 0.001
    assert adapt_raw(json.dumps(d), 0.1, THRESHOLD, MAX_AGE, SCHEMA)['status_reason'] == 'low_confidence'


def test_malformed_json_is_invalid_schema():
    out = adapt_raw('{не JSON', 0.1, THRESHOLD, MAX_AGE, SCHEMA)
    assert (out['status'], out['status_reason']) == ('unknown', 'invalid_schema')


# ---------- 3. round-trip JSON → ROS → JSON ----------

class _MsgShim:
    """Мини-копия msg-пакета, пока ROS-пакет не собран; поля совствуют .msg."""


def _scene_msg_class():
    from types import SimpleNamespace
    class Stamp:
        def __init__(self):
            self.sec = 0
            self.nanosec = 0

    class Header:
        def __init__(self):
            self.stamp = Stamp()
            self.frame_id = ''

    class SceneDescription:
        STATUS_VALID = 0
        STATUS_UNKNOWN = 1

        def __init__(self):
            self.header = Header()
            self.version = 0
            self.status = 0
            self.status_reason = ''
            self.traffic_light = 255
            self.direction_sign = 255
            self.lane_offset_m = 0.0
            self.has_stop_line = False
            self.stop_line_distance_m = 0.0
            self.has_turn = False
            self.turn_distance_m = 0.0
            self.has_obstacle = False
            self.obstacle_distance_m = 0.0
            self.confidence = 0.0
            self.source = ''

    return SimpleNamespace(SceneDescription=SceneDescription)


@pytest.mark.parametrize('name', ['scene-clear.json', 'scene-low-confidence.json',
                                  'scene-stale.json', 'scene-extra-command.json'])
@pytest.mark.parametrize('now_s', [0.1, 2.0])
def test_roundtrip_json_ros_json(name, now_s):
    adapted = adapt_raw(raw(name), now_s, THRESHOLD, MAX_AGE, SCHEMA)
    mod = _scene_msg_class()
    msg = mapping.to_ros(adapted, mod)
    back = mapping.to_json(msg)
    assert back['version'] == 1
    assert back['status'] == adapted['status']
    assert back['status_reason'] == adapted['status_reason']
    assert back['frame_id'] == adapted['frame_id']
    # метка времени: sec + nanosec ↔ stamp_s с округлением
    expected_sec = int(adapted['stamp_s'])
    expected_nsec = round((adapted['stamp_s'] - expected_sec) * 1e9)
    assert (msg.header.stamp.sec, msg.header.stamp.nanosec) == (expected_sec, expected_nsec)
    assert abs(back['stamp_s'] - adapted['stamp_s']) < 1e-9
    # null ↔ has_* = false
    for json_field, has_field in (('stop_line_distance_m', 'has_stop_line'),
                                  ('turn_distance_m', 'has_turn'),
                                  ('obstacle_distance_m', 'has_obstacle')):
        value = adapted[json_field]
        assert getattr(msg, has_field) == (value is not None)
        back_value = back[json_field]
        if value is None:
            assert back_value is None
        else:
            assert abs(back_value - value) < 1e-6  # float32-допуск
    # все enum сохранены
    assert back['traffic_light'] == adapted['traffic_light']
    assert back['direction_sign'] == adapted['direction_sign']


def test_stamp_fraction_rounding():
    assert mapping.stamp_s_to_ros(2.0) == (2, 0)
    assert mapping.stamp_s_to_ros(0.0) == (0, 0)
    sec, nsec = mapping.stamp_s_to_ros(1.0000000005)  # округление к следующему наносекунду
    assert (sec, nsec) == (1, 1)
    sec, nsec = mapping.stamp_s_to_ros(3.9999999999)  # carry в целую секунду
    assert (sec, nsec) == (4, 0)
    assert mapping.stamp_s_from_ros(4, 0) == 4.0


def test_unknown_enum_keyerror_adapted_before_to_ros():
    adapted = json.loads(raw('scene-clear.json'))
    adapted['traffic_light'] = 'blinking'
    mod = _scene_msg_class()
    with pytest.raises(KeyError):
        mapping.to_ros(adapted, mod)
    # а через полный путь adapt_raw это уже канонический unknown
    out = adapt_raw(json.dumps(adapted), 0.1, THRESHOLD, MAX_AGE, SCHEMA)
    assert (out['status'], out['status_reason']) == ('unknown', 'invalid_schema')


# ---------- 4. ключ кэша: пять компонентов ----------

BASE_KEY_ARGS = dict(image_sha256='a' * 64, prompt_sha256='b' * 64,
                     model_id='qwen3.8-27b',
                     generation_config={'temperature': 0.0, 'max_tokens': 256, 'seed': 7})


def key(**over):
    args = copy.deepcopy(BASE_KEY_ARGS)
    args.update(over)
    return build_cache_key(**args)


def test_key_is_sha256_canonical_json():
    import hashlib
    expected = hashlib.sha256(canonical_json({
        'generation_config': BASE_KEY_ARGS['generation_config'],
        'image_sha256': 'a' * 64,
        'model_id': 'qwen3.8-27b',
        'prompt_sha256': 'b' * 64,
        'schema_version': 1,
    }).encode('utf-8')).hexdigest()
    assert key() == expected


def test_every_component_changes_key():
    base = key()
    assert key(image_sha256='c' * 64) != base
    assert key(prompt_sha256='d' * 64) != base
    assert key(model_id='other-model') != base
    assert key(generation_config={'temperature': 0.7, 'max_tokens': 256,
                                  'seed': 7}) != base
    assert key(schema_version=2) != base


def test_defect_dropping_component_collides():
    """Дефектный ключ (без prompt/model/config) возвращает СТАРУЮ сцену."""
    changed = key(prompt_sha256='e' * 64, model_id='other',
                  generation_config={'temperature': 1.0, 'max_tokens': 8, 'seed': 1})
    defective_old = key(incomplete_components=['prompt_sha256', 'model_id',
                                               'generation_config'])
    defective_new = build_cache_key(
        image_sha256=BASE_KEY_ARGS['image_sha256'], prompt_sha256='e' * 64,
        model_id='other',
        generation_config={'temperature': 1.0, 'max_tokens': 8, 'seed': 1},
        incomplete_components=['prompt_sha256', 'model_id', 'generation_config'])
    assert defective_old == defective_new   # коллизия: ответ не переспрашивается
    assert changed != key()                 # полный ключ её исключает


def test_cache_hit_miss_backend_calls(tmp_path):
    calls = []

    def backend():
        calls.append(1)
        return raw('scene-clear.json')

    cache = CacheStore(tmp_path / 'cache')
    k = key()
    raw1, hit1 = fetch_with_cache(cache, k, backend)
    raw2, hit2 = fetch_with_cache(cache, k, backend)
    assert (hit1, hit2) == (False, True)
    assert len(calls) == 1          # попадание backend не вызывает
    assert raw1 == raw2


def test_live_without_backend_raises():
    """Скрытый сетевой вызов запрещён: без backend live падает явно."""
    import rclpy
    from scene_adapter.scene_adapter_node import SceneAdapterNode
    if not rclpy.ok():
        rclpy.init()
    with pytest.raises(RuntimeError, match='backend'):
        node = SceneAdapterNode(
            backend=None, mode='live', now_s_override=0.1,
            schema_path=str(WS / 'contracts/scene-description-v1.schema.json'))
        node.destroy_node()
