"""Нода scene_adapter: mock/cache/live → /perception/scene (SceneDescription v1).

Режимы:
  mock  — читают fixture_path как сырой ответ;
  cache — ключ кэша из пяти компонентов; hit НЕ вызывает backend, miss —
          вызывает внедрённый backend и сохраняет ответ;
  live  — требует явно внедрённый backend, иначе понятная ошибка вместо
          скрытого сетевого вызова.
Проверка схемы/возраста/уверенности — до публикации; отказ = канонический
unknown с причиной и исходными stamp/frame. Свободный текст модели дальше
адаптера не передаётся.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

import rclpy
from rclpy.node import Node
from robotics_course_interfaces.msg import SceneDescription

from scene_adapter.contract import (
    adapt_raw, build_cache_key, canonical_json, canonical_unknown, fetch_with_cache,
    load_schema, sha256_file)
from scene_adapter.mapping import to_ros


class SceneAdapterNode(Node):
    def __init__(self, backend: Optional[Callable[[], str]] = None,
                 now_s_override: float = -1.0, once: bool = True,
                 mode: Optional[str] = None, schema_path: Optional[str] = None,
                 fixture_path: Optional[str] = None,
                 cache_dir: Optional[str] = None) -> None:
        """mode/schema_path/fixture_path — аргументы конструктора для тестов;
        в рантайме те же значения задаются параметрами ноды (--ros-args)."""
        super().__init__('scene_adapter')
        self.declare_parameter('mode', 'mock')
        self.declare_parameter('fixture_path', '')
        self.declare_parameter('cache_dir', '.cache/vlm')
        self.declare_parameter('prompt_path', '')
        self.declare_parameter('model_id', 'unconfigured')
        self.declare_parameter('generation_config', '')
        self.declare_parameter('abstain_threshold', 0.5)
        self.declare_parameter('max_age_s', 0.25)
        self.declare_parameter('schema_path', '')
        self.declare_parameter('cache_key_components', '')  # только для демонстрации дефекта

        self.mode = mode or self.get_parameter('mode').value
        self.fixture_path = fixture_path or self.get_parameter('fixture_path').value
        self.backend = backend
        self.now_override = float(now_s_override)
        self.abstain_threshold = float(self.get_parameter('abstain_threshold').value)
        self.max_age_s = float(self.get_parameter('max_age_s').value)
        schema = schema_path or self.get_parameter('schema_path').value
        if not schema:
            raise RuntimeError('нужен параметр schema_path')
        self.schema = load_schema(Path(schema))
        self.cache_dir = Path(cache_dir or self.get_parameter('cache_dir').value)

        if self.mode == 'live' and self.backend is None:
            raise RuntimeError(
                'режим live требует явно настроенного backend — '
                'скрытый сетевой вызов запрещён контрактом')

        self.pub = self.create_publisher(SceneDescription, '/perception/scene', 10)
        self._once = once
        self._done = False
        self._timer = self.create_timer(0.1, self._tick)

    # --- вспомогательное ---

    def now_s(self) -> float:
        if self.now_override >= 0.0:
            return self.now_override
        clock = self.get_clock()
        return clock.now().nanoseconds / 1e9

    def _raw_and_source(self) -> tuple[str, str]:
        if self.mode == 'mock':
            raw = Path(self.fixture_path).read_text(encoding='utf-8')
            return raw, 'mock'
        key = self.cache_key()
        from scene_adapter.contract import CacheStore
        cache = CacheStore(self.cache_dir)
        if self.mode == 'cache':
            raw, hit = fetch_with_cache(cache, key, self.backend)
            return raw, ('cache' if hit else 'mock')
        if self.mode == 'live':
            # live: всегда заново, но только через внедрённый backend
            raw = self.backend()
            cache.put(key, raw)
            return raw, 'live'
        raise RuntimeError(f'неизвестный режим: {self.mode}')

    def cache_key(self) -> str:
        gen_path = Path(self.get_parameter('generation_config').value)
        generation_config = __import__('json').loads(gen_path.read_text(encoding='utf-8'))
        image_sha256 = sha256_file(Path(self.fixture_path))
        prompt_sha256 = sha256_file(Path(self.get_parameter('prompt_path').value))
        dropped = [c for c in self.get_parameter('cache_key_components').value.split(',')
                   if c.strip()]
        return build_cache_key(
            image_sha256=image_sha256, prompt_sha256=prompt_sha256,
            model_id=self.get_parameter('model_id').value,
            generation_config=generation_config,
            incomplete_components=dropped or None)

    # --- основной путь ---

    def process_once(self) -> dict:
        raw, source = self._raw_and_source()
        scene = adapt_raw(raw, self.now_s(), self.abstain_threshold, self.max_age_s,
                          self.schema)
        scene = dict(scene)
        scene['source'] = source
        try:
            msg = to_ros(scene, SceneDescription)
        except KeyError:
            # неизвестное enum-значение — ошибка адаптера, канонический unknown
            scene = canonical_unknown('invalid_schema', scene.get('stamp_s', 0.0),
                                      scene.get('frame_id', 'base_link'))
            scene['source'] = source
            msg = to_ros(scene, SceneDescription)
        self.pub.publish(msg)
        return scene

    def _tick(self) -> None:
        if self._done:
            return
        scene = self.process_once()
        self.get_logger().info(
            f'scene {scene["status"]} reason={scene["status_reason"]!r} '
            f'source={scene["source"]}')
        if self._once:
            self._done = True
            self._timer.cancel()


def main(args=None) -> None:
    rclpy.init(args=args)
    # once=False: рантайм-нода переопубликует кадр до Ctrl+C, чтобы ros2cli
    # успел discovery (одиночное сообщение тонет — см. AGENTS.md, грабли ПР10)
    node = SceneAdapterNode(once=False)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
