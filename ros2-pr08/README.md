# ПР08. Локализация: карта + AMCL, цепочка map→odom

Workspace — `ros2-pr08/`, пакет `src/localization_case` (+ симлинки
`course_description`, `course_simulation` из ПР06/ПР07), контейнер
`pr08-humble`, DDS-домен 15, курс-кит `v1-w12`. Команды повторения —
[GUIDE.md](GUIDE.md).

## Что сделано

- `localization.launch.py` — `nav2_map_server` (абсолютный `map:=` →
  `yaml_filename`), `nav2_amcl` и `nav2_lifecycle_manager` по обязательному
  профилю `config/amcl.yaml` (кадры `map/odom/base_link`, `/vehicle/scan`,
  стартовая поза `0,0,0`, `use_sim_time`). Профиль не правится; два
  launch-переопределения диктует replay: `odom → /vehicle/odom` (AMCL Humble
  подписан на `/odom`, которого в записи нет) и `transform_tolerance: 2.0`
  (профильные 0.2 с MessageFilter съедают все сканы при RTF≈0.5).
- `measure_localization.py` — метрики по симуляционному времени (`/clock`
  player'а): 10 запросов `map→odom` в sim-секунду, окно 20 с после warmup
  10 с = 200 запросов (целочисленное расписание `s + k*0.1`, без дрейфа),
  счёт `/amcl_pose` в окне и медиана `cov[0]+cov[7]`; пишет JSON.
- Тесты: `colcon test --packages-select localization_case` — 14 passed
  (расписание окна, availability, медиана, фильтр по sim-штампу, профиль
  AMCL: кадры/топики/поза/sim-time).
- Вход: движущая запись `fixtures/pr08-run3` (mcap 41.9 с, x 0→5 м; гейт
  движения + пост-валидация в `record_motion3.sh`), карта кита
  `evidence/pr08/map.*` (SHA-256 совпадают с контрактом).

## Стадии

- **Собрать**: replay записи + AMCL; `tf2_echo map odom` живой, дерево
  `map→odom (AMCL) → base_link (запись) → lidar_link (tf_static)`.
- **Сломать**: копия профиля с `base_frame_id: chassis` — AMCL осыпается
  `Couldn't transform from lidar_link to chassis: "chassis" ... does not
  exist`, фильтр не обновляется, `/amcl_pose` пуст
  (`defect-broken.txt`, `defect-symptom.txt`). Дефектный AMCL свёрнут
  SIGINT при живом `/clock`, затем player.
- **Доказать**: эталонный профиль, свежий граф и буфер tf2, тот же replay —
  `tf_availability 1.0 (200/200)`, 49 поз в окне, медиана ковариации
  0.0517 м² (пороги ≥0.95, ≥10, ≤0.25). Отчёт `evidence/pr08/localization.json`
  проходит `tools/validate_localization.py` (`schema-check.txt`).

## Изоляция

Свои контейнер (`pr08-humble`), workspace и DDS-домен 15; Gazebo не
используется (вход — bag), `GZ_PARTITION=pr08` экспортируется в скриптах
записи. Графы других лаб не видны и не трогаются.

## Детали и грабли

Разбор — в `evidence/pr08/tf.md` (в т.ч. почему ложно-зелёная доступность
200/200 совмещалась с мёртвым фильтром и как стоячая запись убивает метрики).
