# ПР10 · GUIDE

Контейнер `pr10-humble` (DDS-домен 19), workspace `/work/ros2-pr10`.
На хосте при незапущенном контейнере: `docker start pr10-humble`.

## Оглавление

1. [Собрать: сборка и тесты](#1-собрать-сборка-и-тесты)
2. [Живой показ: valid и unknown](#2-живой-показ-valid-и-unknown)
3. [Сломать/Доказать: коллизия кэша](#3-сломатьдоказать-коллизия-кэша)
4. [Schema-check и автопроверка](#4-schema-check-и-автопроверка)
5. [Остановка](#5-остановка)

## 1. Собрать: сборка и тесты

Окно контейнера (хост):

```bash
docker exec -it pr10-humble bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=19
unset DISPLAY
cd /work/ros2-pr10
```

(внутри контейнера; дальше все блоки — отсюда)

```bash
sudo apt-get update && sudo apt-get install -y python3-jsonschema   # в контейнере root — без sudo
colcon build --symlink-install --packages-up-to scene_adapter
source install/setup.bash
colcon test --packages-select scene_adapter
colcon test-result --verbose
# ожидаем: Summary: 37 tests, 0 errors, 0 failures, 0 skipped
```

## 2. Живой показ: valid и unknown

Окно A (из шага 1, с `source install/setup.bash`):

```bash
ros2 run scene_adapter scene_adapter --ros-args \
  -p mode:=mock \
  -p schema_path:=/work/ros2-pr10/contracts/scene-description-v1.schema.json \
  -p fixture_path:=/work/ros2-pr10/fixtures/vlm/scene-clear.json \
  -p max_age_s:=1e12
# в логе: scene valid reason='' source=mock; нода живёт до Ctrl+C и переопубликует кадр
# max_age_s:=1e12 нужен, потому что в mock-фикстуре записан stamp_s: 0.0, а нода
# сверяет возраст с текущими часами: без этого порога любой записанный ответ
# считается stale_input (в unknown-варианте ниже тот же порог наоборот 1e-9)
```

Окно B:

```bash
docker exec -it pr10-humble bash
source /opt/ros/humble/setup.bash && source /work/ros2-pr10/install/setup.bash
export ROS_DOMAIN_ID=19
ros2 interface show robotics_course_interfaces/msg/SceneDescription
ros2 topic echo /perception/scene --once
# ожидаем: status: 0, status_reason: '', traffic_light: 3, confidence: 0.91
```

Unknown-вариант (в окне A Ctrl+C и заново с stale-фикстурой):

```bash
ros2 run scene_adapter scene_adapter --ros-args \
  -p mode:=mock \
  -p schema_path:=/work/ros2-pr10/contracts/scene-description-v1.schema.json \
  -p fixture_path:=/work/ros2-pr10/fixtures/vlm/scene-stale.json \
  -p max_age_s:=1e-9
# в окне B: ros2 topic echo /perception/scene --once
# ожидаем: status: 1, status_reason: stale_input, confidence: 0.0
```

Примечание: `--once` до появления издателя может напечатать «does not appear to
be published yet» — это discovery, повтори команду.

## 3. Сломать/Доказать: коллизия кэша

Скрипт демонстрации (окно контейнера):

```bash
cd /work/ros2-pr10 && python3 - <<'PY'
import sys
sys.path.insert(0, "src/scene_adapter/scene_adapter")
from contract import build_cache_key
base = dict(image_sha256="a"*64, prompt_sha256="b"*64, model_id="m1",
            generation_config={"temperature": 0.0, "max_tokens": 256, "seed": 7})
new_all = dict(image_sha256="a"*64, prompt_sha256="c"*64, model_id="m2",
               generation_config={"temperature": 0.7, "max_tokens": 32, "seed": 9})
drop = ["prompt_sha256", "model_id", "generation_config"]
print("коллизия дефектного ключа:",
      build_cache_key(**base, incomplete_components=drop)
      == build_cache_key(**new_all, incomplete_components=drop))
print("полный ключ различает:", build_cache_key(**base) != build_cache_key(**new_all))
PY
# ожидаем: True / True; разбор — evidence/pr10/defect-collision.txt и abstain.md
```

`incomplete_components` — только переключатель демонстрации дефекта; рабочий
путь всегда строит полный пятикомпонентный ключ (регрессии — в тестах).

## 4. Schema-check и автопроверка

```bash
python3 - <<'PY'
import json, jsonschema
schema = json.load(open("contracts/scene-description-v1.schema.json"))
for name in ("scene-clear", "scene-low-confidence", "scene-stale", "scene-extra-command"):
    data = json.load(open(f"fixtures/vlm/{name}.json"))
    try:
        jsonschema.validate(data, schema); print(name, "OK")
    except jsonschema.ValidationError as e:
        print(name, "FAIL —", e.message[:60])
PY
# ожидаем: три OK (их отсекает abstain-политика), extra-command FAIL (поле drive)
```

Хост, корень репозитория:

```bash
python3 .course-kit/v1/tools/check_practice.py PR10 --submission ros2-pr10
python3 tools/check_submission.py | tail -1
```

## 5. Остановка

Ctrl+C в окне A; на хосте:

```bash
docker exec pr10-humble bash -c 'pkill -INT -f "[s]cene_adapter"; sleep 3; ros2 daemon stop; true'
docker stop pr10-humble   # по желанию
```
