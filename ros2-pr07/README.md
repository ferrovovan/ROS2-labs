# ПР07. Gazebo и мост ros_gz

Workspace — `ros2-pr07/`, пакеты `src/course_simulation` (+ `course_description`
из ПР06), контейнер `pr07-humble` (Humble + Fortress), домен 14, курс-кит
`v1-w07`. Команды повторения — [GUIDE.md](GUIDE.md).

## Что сделано

- Вход курса: `models/course_ackermann/`, `worlds/mcity-minimal.sdf`,
  `config/bridge.yaml` из `.course-kit/v1` (SHA комплекта — в CI репозитория).
- `simulation.launch.py` — один запуск: Gazebo-сервер
  (`ign gazebo -s -r --headless-rendering`, OGRE2/EGL surfaceless, X не нужен),
  robot_state_publisher (ПР06), ОДИН `ros_gz_bridge` и оба адаптера; аргументы
  `world`, `bridge_config`, `headless`, `vehicle_ns` (namespace нод не меняет
  абсолютные имена bridge/SDF — контракт сохранён).
- `ackermann_gz_adapter`: `/drive/safe` (AckermannDriveStamped) →
  `v=clamp(speed,0,1.2)`, `ω=v·tan(clamp(δ,±0.45))/0.8` → `/vehicle/gz_cmd_vel`;
  NaN/∞ и возраст >0,25 с → нулевой Twist с причиной, последняя команда не
  повторяется. `drive_source` — тестовый источник со свежим stamp из `/clock`.
- `odom_adapter`: `/vehicle/odom_gz` (frames `course_ackermann/odom→…base_link`)
  → `/vehicle/odom` (`odom→base_link`), stamp/pose/twist/covariance сохраняются,
  чужой префикс и NaN отклоняются; единственный владелец dynamic tf.
- Тесты: `pytest src/course_simulation/test` — 15 passed (прямое движение,
  поворот,clamp, ноль, stale, NaN, нормализация, метка tf).
- QoS: в Humble 0.244 `qos_profile` из bridge.yaml НЕ применяется (проверено
  `topic info -v`), сенсорный best_effort задан `qos_overrides`
  (`config/bridge-qos.yaml`); odom/команды — reliable, `/tf_static` —
  RELIABLE+TRANSIENT_LOCAL (1 издатель).

## Стадии

- **Собрать**: headless-мир без окна (`headless.txt`), `/clock` и сенсоры через
  мост; RTF ~0.45–0.7 (софт-рендер swrast) объясняет измеренные hz ниже
  заявленных (update_rate считается по sim-времени).
- **Сломать**: в копии `bridge-broken.yaml` gz-топик IMU — `/vehilce/imu`.
  Мост остаётся ROS-издателем пустого `/vehicle/imu`: `topic info -v` —
  Publisher count 1, `echo --once` — exit=124, а `gz topic -e` данные даёт
  (`defect-broken.txt`).
- **Доказать**: возврат на `bridge.yaml`, тот же единственный мост — `echo`
  exit=0; команда ROS↔Gazebo совпадает побитово, odom x 0→3.09, tf2_echo то же
  (`defect-fixed.txt`, `drive-path.txt`).
- **Запись**: `fixtures/pr07-sensors` (mcap, `--use-sim-time`) ≥30 с, все семь
  топиков ненулевые — `bag-info.txt`; bag — неизменный вход ПР08 (в Git не
  обязательен, >200 МБ).

## Вывод

`ros2 topic info -v` показывает участников, но не прохождение данных: при
опечатке gz-имени bridge молча публикует пустоту — нужны ограниченный `echo
--once` и чтение gz-топика. Один bridge на систему; второй дал бы двух
издателей тех же топиков.

## Evidence

`evidence/pr07/` — `headless.txt`, `headless-broken.txt`, `headless-fixed.txt`,
`drive-path.txt`, `defect-broken.txt`, `defect-fixed.txt`, `sensor-rates.txt`,
`sensors.json`, `odom-adapter.md`, `bag-info.txt`, `tests.txt`.
