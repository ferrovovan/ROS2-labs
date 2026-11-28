# ПР09 · Восприятие: от картинки к измерению — GUIDE

Всё делается в контейнере `pr09-humble` (DDS-домен 18), workspace `/work/ros2-pr09`.
Окна для ручного прогона: на хосте

```bash
cd ~/NSU/ROS2-course/ros2-pr09
setsid ./term.sh A </dev/null >/dev/null 2>&1 &   # окно A: нода
setsid ./term.sh B </dev/null >/dev/null 2>&1 &   # окно B: наблюдатель
```

(на хосте, если контейнер ещё не запущен: `docker start pr09-humble`).

## Оглавление

1. [Собрать: метрики до дефекта](#1-собрать-метрики-до-дефекта)
2. [Сломать: утечка в разбиении](#2-сломать-утечку-в-разбиении)
3. [Доказать: исправить разбиение и пересчитать](#3-доказать-исправить-разбиение-и-пересчитать)
4. [ROS-нода: живой показ 2D + глубина](#4-ros-нода-живой-показ-2d--глубина)
5. [Тесты](#5-тесты)
6. [Автопроверка](#6-автопроверка)
7. [Остановка](#7-остановка)

## 1. Собрать: метрики до дефекта

Хост, корень репозитория `~/NSU/ROS2-course` (evaluator не требует ROS):

```bash
mkdir -p ros2-pr09/data ros2-pr09/evidence/pr09
cp .course-kit/v1/fixtures/pr09/manifest-leaky.json ros2-pr09/data/manifest.json
python3 .course-kit/v1/tools/evaluate_perception.py \
  --fixture .course-kit/v1/fixtures/pr09 --manifest ros2-pr09/data/manifest.json \
  --allow-leak --output ros2-pr09/evidence/pr09/metrics-before.json
# ожидаем: f1 = 1.0 при split_valid = false и трёх нарушениях в split_issues
```

## 2. Сломать: утечка в разбиении

Тот же утекающий манифест, но evaluator запускается БЕЗ `--allow-leak` — он
замечает нарушение контракта и отказывается считать:

```bash
python3 .course-kit/v1/tools/evaluate_perception.py \
  --fixture .course-kit/v1/fixtures/pr09 --manifest ros2-pr09/data/manifest.json \
  --output /tmp/leaky-out.json
echo exit=$?   # ненулевой: «Разбиение содержит утечку или нарушает неизменяемый контракт»
python3 - <<'PY'
import json
m = json.load(open('/tmp/leaky-out.json'))
print('f1(утка) =', m['metrics']['f1'], '| split_valid =', m['split_valid'])
[print(' -', i) for i in m['split_issues']]
PY
# ожидаем: f1(утка) = 1.0 и три строки нарушений (пересечение capture_id,
# calibration не по контракту, test не по контракту)
```

## 3. Доказать: исправить разбиение и пересчитать

Правим ТОЛЬКО списки `calibration`/`test` в `data/manifest.json` по
неизменяемому `split-contract.json` (capture-a/b → calibration, capture-c/d →
test); изображения, метки, контракт и конфиг детектора не трогаем:

```bash
python3 - <<'PY'
import json
p = 'ros2-pr09/data/manifest.json'
m = json.load(open(p))
m['calibration'] = ['sample-01', 'sample-02', 'sample-03', 'sample-04']
m['test'] = ['sample-05', 'sample-06']
json.dump(m, open(p, 'w'), ensure_ascii=False, indent=2)
print('manifest fixed')
PY
python3 .course-kit/v1/tools/evaluate_perception.py \
  --fixture .course-kit/v1/fixtures/pr09 --manifest ros2-pr09/data/manifest.json \
  --output ros2-pr09/evidence/pr09/metrics.json
# ожидаем: precision 0.5, recall 0.5, f1 0.5 (FN sample-05 + FP sample-06),
# split_valid = true; разбор ошибок — evidence/pr09/errors.md
```

## 4. ROS-нода: живой показ 2D + глубина

Окно A (сборка уже была бы лишней, если пакет собран — сборка один раз):

```bash
colcon build --symlink-install
source install/setup.bash
ros2 run perception_baseline perception_node \
  --ros-args \
  -p detector_config:=/work/.course-kit/v1/fixtures/pr09/baseline-detector.json \
  -p calibration_config:=/work/.course-kit/v1/fixtures/pr09/calibration.json
```

Окно B — подать одиночную пару RGB+depth из fixture (кадр sample-06):

```bash
source /opt/ros/humble/setup.bash && cd /work/ros2-pr09 && source install/setup.bash
python3 src/perception_baseline/tools/send_fixture_pair.py
# ожидаем в логе: «sample-06 published: 2 detections expected»
```

Окно B (пока кадр подаётся, подаватель шлёт его ~2 с — при пустых выводах
повтори команду подачи и эхо) — посмотреть результат:

```bash
ros2 topic echo --once /perception/detections_2d   # 2 detections, frame camera_optical_frame
ros2 topic echo --once /perception/objects_3d      # pose.position x=-0.4375, y=-0.1875, z=1.0 — точка поверхности
ros2 topic echo --once /perception/status          # message: 3D ok, reason: ok
```

Отказ проверяется тестами (нулевая глубина, чужой stamp, чужой frame, нет
depth): `objects_3d` пустой, в `/perception/status` причина, 2D остаётся.

## 5. Тесты

Окно A (если нода из раздела 4 ещё работает — сначала `Ctrl+C` и 3 секунды
подождать: две PerceptionNode в одном графе ловят кадры тестов и один тест
спотыкается):

```bash
colcon test --packages-select perception_baseline
colcon test-result --verbose
# ожидаем: Summary: 8 tests, 0 errors, 0 failures, 0 skipped
```

## 6. Автопроверка

Хост, корень репозитория:

```bash
python3 .course-kit/v1/tools/check_practice.py PR09 --submission ros2-pr09
python3 tools/check_submission.py | tail -1
#   «на доработку — отсутствует report.json» — так у всех ПР02–ПР09, report.json
#   не заводим; required_paths манифеста pr09 при этом полны (проверяет CI)
#   в tail -1 CI — состав; если красное из-за pr10+ — это не про ПР09
```

## 7. Остановка

В окне A — Ctrl+C (SIGINT) ноде. На хосте при завершении работы:

```bash
docker exec pr09-humble bash -c 'pkill -INT -f "[p]erception_node"; sleep 3; ros2 daemon stop; true'
docker stop pr09-humble   # по желанию
```
