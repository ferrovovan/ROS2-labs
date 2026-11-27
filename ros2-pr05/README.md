# ПР05. Launch с аргументами, namespace, QoS best_effort/reliable и запись MCAP

Workspace — `ros2-pr05/` (`src/patrol` из ПР04 + `pose_relay`/`pose_sink` +
`src/course_bringup`), контейнер `pr02-humble`, домен 16. В образе нужен
`ros-humble-rosbag2-storage-mcap`. Команды повторения — [GUIDE.md](GUIDE.md).
Прогнано заново 20.11.2026: полный цикл зелёный (bag 715 сообщений за 11 с,
replay с overrides подтверждён).

## Что сделано

- `pose_relay`: подписка `/turtle1/pose` → издатель относительного
  `sensor_pose` (`turtlesim/msg/Pose`) с QoS **best_effort**
  (VOLATILE, keep_last).
- `pose_sink`: подписчик с надёжностью из параметра `reliability`.
- `course_bringup/launch/patrol.launch.py`: аргументы `namespace` (robot_a),
  `record` (false), `bag_dir`, `subscriber_reliability` (reliable); ноды в
  `namespace=`, remap выхода patrol в `/turtle1/cmd_vel`; рекордер —
  `ExecuteProcess(cmd=['ros2','bag','record',...])` под `IfCondition(record)`
  (в Humble `cmd=`, не `command=`; топики — позиционные аргументы).
- `python3 -m pytest src/patrol/test` → 10 passed.

## Стадии

- **Сломать** (`subscriber_reliability:=reliable`): топик виден, сообщений
  нет; в логе launch и у `ros2 topic echo` — `incompatible QoS ...
  RELIABILITY`, echo с reliable → exit=124.
- **Доказать** (`subscriber_reliability:=best_effort record:=true`): echo с
  best_effort → поза, exit=0; после `Ctrl+C` launch — MCAP записан
  (`ros2 bag info`: 1 поток, сообщения Pose); replay с
  `config/qos-overrides.yaml` сохраняет тот же профиль: reliable → exit=124,
  best_effort → поза.

## Вывод

Издатель best effort не может обслужить подписчика reliable: топик
обнаруживается, но сообщения не доставляются — profile-check нужен и на живом
потоке, и на replay (MCAP хранит сообщения, но не аргументы запуска).
Рекордер не пишет в уже существующий каталог `bag_dir` — каталог должен
отсутствовать.

## Evidence

`evidence/pr05/` — `qos-before.txt`, `qos-after.txt`, `bag-metadata.yaml`,
`bag/bag_0.mcap`, `tests.txt`, `config/qos-overrides.yaml`, логи launch.
