# ПР10 · Abstain-политика и коллизия кэша

## Выбранные пороги

- `abstain_threshold = 0.5`
- `max_age_s = 0.25`
- `now_s` в тестах — явный якорь управляемой шкалы (fixture: stamp_s = 0 или 1);
  mock/кэш сохраняют исходный stamp, часы входа и проверки — одна шкала.

## Ожидаемый status_reason для каждого отказа

| Вход | now_s | status | status_reason | Механизм |
|---|---:|---|---|---|
| scene-clear.json | 0.1 | valid | `""` | — |
| scene-low-confidence.json | 0.1 | unknown | `low_confidence` | confidence 0.24 < 0.5 |
| scene-stale.json | 2.0 | unknown | `stale_input` | возраст 2.0−1.0 > 0.25 |
| scene-extra-command.json | 0.1 | unknown | `invalid_schema` | доп. поле `drive` → `additionalProperties:false` |

Проверка схемы — JSON Schema из контракта (`schema-check.txt`: первые три
fixtures СХЕМУ проходят, их отсекает политика; `drive` отсекает сама схема).
У канонического unknown: `traffic_light/direction_sign = unknown`,
все `*_distance_m = null`, `confidence = 0`, а `stamp_s/frame_id` сохранены из
исходного наблюдения. Пороговые случаи покрыты тестами: возраст ровно
`max_age_s` ещё свежий, уверенность ровно `threshold` ещё уверенная;
неизвестный enum и не-JSON → `invalid_schema`.

## Наблюдаемая коллизия дефектного ключа (`defect-collision.txt`)

Ключ = SHA-256 канонического JSON из пяти компонентов: `image_sha256`,
`prompt_sha256` (от фактически использованного файла), `model_id`,
`generation_config` (весь), `schema_version`.

Временный дефектный вариант исключал `prompt_sha256`, `model_id` и
`generation_config`: после смены промпта, модели и конфигурации ключ
остался **тем же** (`8e432230…bdaf7` = `8e432230…bdaf7`, коллизия True) —
`CacheStore` отдал старую сырую сцену, backend не вызывался (cache hit вместо
переспроса). Полный ключ различает любое изменение пяти компонентов
(тесты `test_every_component_changes_key`,
`test_defect_dropping_component_collides`, регрессии на ROS-уровне ноды в
`test_cache_key_changes_per_component_at_node_level`: hit не зовёт backend,
miss — зовёт ровно один раз).

Режим `live` без явно внедрённого backend поднимает RuntimeError вместо
скрытого сетевого вызова (`test_live_without_backend_raises`); обязательные
тесты работают только с mock/cache без сети.
