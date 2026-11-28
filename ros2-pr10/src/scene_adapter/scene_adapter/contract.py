"""Чистое ядро адаптера ПР10: схема → abstain → ключ кэша. Без ROS и сети."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Optional

import jsonschema

CANONICAL_UNKNOWN = {
    'traffic_light': 'unknown',
    'direction_sign': 'unknown',
    'stop_line_distance_m': None,
    'turn_distance_m': None,
    'obstacle_distance_m': None,
    'confidence': 0,
}


def load_schema(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding='utf-8'))


def canonical_json(payload: dict) -> str:
    """UTF-8 JSON с отсортированными ключами и без лишних пробелов."""
    return json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def canonical_unknown(reason: str, stamp_s: float, frame_id: str) -> dict:
    """Канонический unknown: метку и frame сохраняем из исходного наблюдения."""
    preserved = {}
    if isinstance(stamp_s, (int, float)) and not isinstance(stamp_s, bool):
        preserved['stamp_s'] = stamp_s
    if isinstance(frame_id, str) and frame_id:
        preserved['frame_id'] = frame_id
    return {
        'version': 1,
        'status': 'unknown',
        'status_reason': reason,
        'source': 'mock',
        'lane_offset_m': 0.0,
        **CANONICAL_UNKNOWN,
        **preserved,
    }


def adapt_raw(raw_text: str, now_s: float, abstain_threshold: float, max_age_s: float,
              schema: dict) -> dict:
    """JSON ответа → SceneDescription-словарь; всё негодное → канонический unknown."""
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError:
        return canonical_unknown('invalid_schema', 0.0, 'base_link')
    stamp = data.get('stamp_s') if isinstance(data, dict) else None
    frame = data.get('frame_id') if isinstance(data, dict) else None
    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError:
        return canonical_unknown('invalid_schema', stamp, frame)
    age = now_s - data['stamp_s']
    if data['confidence'] < abstain_threshold:
        return canonical_unknown('low_confidence', stamp, frame)
    if age > max_age_s:
        return canonical_unknown('stale_input', stamp, frame)
    return data


def build_cache_key(image_sha256: str, prompt_sha256: str, model_id: str,
                    generation_config: dict, schema_version: int = 1,
                    incomplete_components: Optional[list] = None) -> str:
    """SHA-256 канонического JSON payload из пяти компонентов.

    incomplete_components — только для воспроизведения дефекта: перечень
    компонентов, ИСКЛЮЧЁННЫХ из ключа (prompt_sha256/model_id/generation_config).
    """
    dropped = set(incomplete_components or [])
    payload = {'image_sha256': image_sha256, 'schema_version': schema_version}
    if 'prompt_sha256' not in dropped:
        payload['prompt_sha256'] = prompt_sha256
    if 'model_id' not in dropped:
        payload['model_id'] = model_id
    if 'generation_config' not in dropped:
        payload['generation_config'] = generation_config
    return sha256_bytes(canonical_json(payload).encode('utf-8'))


class CacheStore:
    """Сырые ответы бэкенда в cache_dir/<key>.json; hit не вызывает backend."""

    def __init__(self, cache_dir: Path) -> None:
        self.dir = Path(cache_dir)
        self.dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.dir / f'{key}.json'

    def get(self, key: str) -> Optional[str]:
        path = self._path(key)
        return path.read_text(encoding='utf-8') if path.is_file() else None

    def put(self, key: str, raw: str) -> None:
        self._path(key).write_text(raw, encoding='utf-8')


def fetch_with_cache(cache: CacheStore, key: str, backend: Optional[Callable[[], str]]):
    """(raw, from_cache). Промах вызывает backend и сохраняет ответ."""
    cached = cache.get(key)
    if cached is not None:
        return cached, True
    if backend is None:
        raise RuntimeError('cache miss, но backend не настроен')
    raw = backend()
    cache.put(key, raw)
    return raw, False
