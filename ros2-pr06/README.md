# ПР06. URDF/Xacro Ackermann-робота, дерево tf2, QoS /tf_static

Workspace — `ros2-pr06/`, пакет `src/course_description`, контейнер
`pr02-humble`, домен 13. Команды повторения — [GUIDE.md](GUIDE.md).
Прогнано заново 20.11.2026: полный цикл зелёный (tf2_echo (0.280, 0, 0.380),
QoS-проверки /tf_static, 5 passed).

## Что сделано

- `urdf/vehicle.urdf.xacro`: xacro-переменные + макросы `box_inertial` /
  `wheel` / `sensor_link`; `base_link` + fixed `camera_link` / `lidar_link` /
  `imu_link` (parent — только `base_link`), knuckle+continuous колёса.
  Размеры из course kit SDF: база 1.05×0.52×0.22 z=0.12, колёсная база 0.8,
  r=0.12, сенсоры (0.28, 0, 0.38); REP-103, СИ.
- `launch/rsp.launch.py`: `Command(xacro …)` → `ParameterValue(str)` →
  robot_state_publisher.
- `python3 -m pytest src/course_description/test` — 5 passed (связность,
  parents, offset, СИ, инерции).

## Стадии

- **Собрать**: `check_urdf` — root `base_link`, 7 детей; `tf2_echo base_link
  lidar_link` → Translation [0.280, 0.000, 0.380]; `view_frames` → frames.pdf.
- **QoS /tf_static**: издатель RSP публикует RELIABLE + TRANSIENT_LOCAL;
  поздний подписчик с `--qos-durability transient_local` получает кадр
  (exit=0), с `volatile` — нет (exit=124). Флаги обязателены: профиль CLI
  по умолчанию не совпадает.
- **Сломать**: у `sensor_link` параметризован `parent`, `lidar_link` повешен
  под `camera_link` — `check_urdf` дерево **принимает**, но `tf2_echo` даёт
  сумму offset (0.560, 0, 0.760), тест ожидаемого родителя падает.
- **Доказать**: возврат `parent=base_link` + полная пересборка пакета (rm
  build/install пакета — symlink-установка не обновляет переименованные
  data_files): тесты снова зелёные, `tf2_echo` снова (0.280, 0.000, 0.380).

## Вывод

Структурная валидность URDF ≠ правильная геометрия: чекер не знает ожидаемых
родителей. Владелец каждого преобразования один (robot_state_publisher) —
перед повторным запуском останавливать прежний launch.

## Evidence

`evidence/pr06/` — `frames.md`, `frames.pdf`/`.gv`, `model-check.txt`,
`tf-qos.txt`, `tests.txt`, tf2_echo и тесты до/сбой/после, логи rsp/rviz.
