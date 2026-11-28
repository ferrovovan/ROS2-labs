# ПР10 · Адаптер VLM: SceneDescription v1

ROS 2-пакеты в `src/`: `robotics_course_interfaces` (msg `SceneDescription.msg`
— дословная копия из course kit `.course-kit/v1/interfaces/msg/`, v1) и
`scene_adapter` (ament_python): чистое ядро (`contract.py`: схема → abstain →
канонический unknown → ключ кэша; `mapping.py`: единственная таблица
JSON ↔ ROS) и нода `scene_adapter` → `/perception/scene`.

Происхождение неизменяемых входов: `contracts/scene-description-v1.schema.json`
и `fixtures/vlm/*.json` — copies из `.course-kit/v1` (SHA-256 сверяются
тестом `test_fixture_schema_copies_match_kit`); промпт `data/prompt.txt` и
`config/generation.json` — учебные заглушки курса.

Режимы: `mock` (fixture как сырой ответ), `cache` (hit не зовёт backend, miss
зовёт и сохраняет), `live` (требует внедрённый backend, иначе явная ошибка —
скрытого сетевого вызова нет). До публикации: `additionalProperties`, типы,
enum, диапазоны, `version`, возраст, порог уверенности; всё негодное →
канонический `unknown` с причиной (`invalid_schema` / `low_confidence` /
`stale_input`), сохранёнными stamp/frame и обнулёнными метриками.

Ключ кэша = SHA-256 канонического JSON `{image_sha256, prompt_sha256,
model_id, generation_config, schema_version}` — изменение любого компонента
даёт cache miss. Дефект (ключ без prompt/model/config → возврат старой сцены)
воспроизведён и исправлен: `evidence/pr10/defect-collision.txt`, `abstain.md`.

Тесты: 37 pytest (`evidence/pr10/tests.txt`) — четыре fixtures, границы
порога/возраста, round-trip JSON→ROS→JSON с float32-допуском, живая ROS-нода
с реальным сообщением, hit/miss backend, пять компонентов ключа.

Изоляция: контейнер **`pr10-humble`**, DDS-домен **19**.
Шаги — в [GUIDE.md](GUIDE.md).
