# ПР08 — самолокализация AMCL: карта → map→odom. Пошаговый повтор

Каждый блок — команды, которые копируются целиком в названное окно/хост.
Ничего подставлять не нужно, кроме явных пометок.

Окна: A и B создаются на **хосте** (из корня репозитория):

```bash
./ros2-pr08/term.sh A     # окно A: локализация (map_server + AMCL)
./ros2-pr08/term.sh B     # окно B: replay записи и измеритель
```

Внутри окон уже: контейнер `pr08-humble`, `source /opt/ros/humble`,
`ROS_DOMAIN_ID=15` (свой домен лабы — изоляция от остальных практик),
`unset DISPLAY`, `cd /work/ros2-pr08` и `source install/setup.bash`.

Если контейнера нет (новая машина) — создать один раз на хосте:

```bash
docker run -d --name pr08-humble --network bridge \
  -v "$PWD":/work -w /work/ros2-pr08 -e ROS_DOMAIN_ID=15 \
  osrf/ros:humble-desktop-full sleep infinity
docker exec pr08-humble apt-get update -qq && docker exec pr08-humble apt-get install -y -qq \
  ros-humble-nav2-amcl ros-humble-nav2-map-server ros-humble-nav2-lifecycle-manager \
  ros-humble-rosbag2-storage-mcap ros-humble-ros-gz ros-humble-ackermann-msgs
```

## 1. Контейнер (хост)

```bash
export DOCKER_HOST=unix:///run/docker.sock
docker start pr08-humble
```

## 2. Сборка (окно A)

```bash
colcon build --symlink-install && source install/setup.bash
```

Ожидаемо: `Summary: 3 packages finished` (localization_case + симлинки
course_description, course_simulation из ПР06/ПР07).

## 3. Тесты (окно A)

```bash
colcon test --packages-select localization_case && colcon test-result --verbose
```

Ожидаемо: `Summary: 14 tests, 0 errors, 0 failures, 0 skipped`.

## 4. Стадия «Доказать»: локализация по записи (окно A)

Перед запуском граф домена обязан быть пуст (`ros2 node list` — пуст; иначе
закрой висящие прогоны: `pkill -INT -f '[l]ocalization.launch'`).

```bash
ros2 launch localization_case localization.launch.py \
  map:=$PWD/evidence/pr08/map.yaml
```

Ожидаемо: `Received a 52 X 24 map @ 0.250 m/pix`, `initialPoseReceived`,
после первых сканов — `createLaserObject`. Окно остаётся занятым — это окно A.

## 5. Replay и измерение (окно B)

Сначала измеритель, потом player (оба в окне B по очереди):

```bash
ros2 run localization_case measure_localization.py \
  --out /tmp/measure_result.json --warmup 10 --duration 20 --hz 10 &
ros2 bag play fixtures/pr08-run3
```

Плей ~90 с реального времени (RTF≈0.5, софт-рендер). Измеритель сам
завершится по концу окна и напечатает строку `measurement done`.

Ожидаемо (пороги контракта; живые числа прогона):

```text
tf_queries_total: 200, tf_availability: 1.0 (>=0.95)
amcl_pose_window_samples: 52 (>=10)
median_xy_covariance_m2: 0.058 (<=0.25)
```

Живая проверка дерева (окно B, пока идёт replay):

```bash
ros2 run tf2_ros tf2_echo map odom
```

Ожидаемо: по мере движения `x` у `map→odom` уходит в отрицательную сторону
(odom «отстаёт» от карты), ошибок `Lookup failed` нет.

## 6. Отчёт и проверка (окно B)

```bash
python3 ../.course-kit/v1/tools/validate_localization.py \
  evidence/pr08/localization.json \
  --schema ../.course-kit/v1/fixtures/pr08/localization-result-v1.schema.json \
  --map-yaml evidence/pr08/map.yaml --map-pgm evidence/pr08/map.pgm
```

Ожидаемо: `PR08 localization.json: схема, метрики и SHA-256 карты корректны`.
Метрики в `evidence/pr08/localization.json` берутся из
`evidence/pr08/measure_result.json` (его пишет измеритель).

## 7. Стадия «Сломать»: base_frame_id: chassis (окна A и B)

Сверни прогон (в окне A `Ctrl-C`, в окне B `Ctrl-C`). Дефект живёт в копии
профиля `src/localization_case/config/amcl-defect.yaml`
(`base_frame_id: chassis  # BROKEN`), эталонный `amcl.yaml` не меняется.

Запуск тот же, только с дефектным профилем (окно A), и replay (окно B):

```bash
ros2 launch localization_case localization.launch.py \
  map:=$PWD/evidence/pr08/map.yaml \
  params_file:=$PWD/src/localization_case/config/amcl-defect.yaml
```

Ожидаемо (первые же секунды replay, в лог окна A, см.
`evidence/pr08/defect-symptom.txt`):

```text
[amcl] [ERROR] Couldn't transform from lidar_link to chassis, ... "chassis"
passed to lookupTransform argument target_frame does not exist.
```

`/amcl_pose` не появляется (`ros2 topic hz /amcl_pose` — пусто). Правильный
порядок остановки: сначала `Ctrl-C` окна A (AMCL умирает при живом `/clock`),
затем окна B — в Jazzy ожидание при мёртвом времени зависает.

## 8. Доказать откат (окна A и B)

Дефектного файла в эталонном запуске нет — повтори раздел 4 (профиль по
умолчанию — `amcl.yaml` с `base_link`), затем раздел 5: тот же replay даёт
зелёные метрики. Проверка, что BROKEN-правка не осталась в эталоне:

```bash
grep -n BROKEN src/localization_case/config/*.yaml
```

Ожидаемо: только одна строка в `amcl-defect.yaml`.

## 9. Запись движения для лабы (только если bag потерян)

`fixtures/pr08-run3` (mcap, 41.9 с, в gitignore) переписывается одной
командой в окне A — внутри есть гейт «робот реально проехал ≥7 м» и
валидация готового файла читалкой:

```bash
bash record_motion3.sh
```

Именно на ней держатся метрики: стоячая запись (odom x≡0) оставляет фильтр
без перевзвешивания частиц — `/amcl_pose` не приходит ни одного, см.
`evidence/pr08/tf.md`.

## 10. Уборка

`Ctrl-C` в окнах A и B; проверить `ros2 node list` — пусто. Контейнер:
`docker stop pr08-humble` (остальные лабы не трогать — у каждой свой
контейнер и домен).
