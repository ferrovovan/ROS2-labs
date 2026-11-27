# ПР02. Пакет turtle_bringup, launch и доставка команд через CLI

Workspace — `ros2-pr02/` (корень папки = workspace colcon), контейнер
`osrf/ros:humble-desktop-full` (`pr02-humble`), домен `ROS_DOMAIN_ID=16`.
Полный набор команд для повторения — в [GUIDE.md](GUIDE.md).

## Что сделано

1. Python-пакет `turtle_bringup` (`ros2 pkg create`, ament_python) c
   `launch/sim.launch.py`, поднимающим `turtlesim_node`; в `setup.py` launch
   установлен в `share/turtle_bringup/launch` через `data_files`.
2. Команда черепахе доставлена из CLI: `ros2 topic pub --once /turtle1/cmd_vel
   geometry_msgs/msg/Twist '{linear: {x: 1.0}, angular: {z: 0.5}}'` — поза
   изменилась x 5.54→6.51, theta 0→0.50 (проверено снова 20.11.2026).
3. Стадия «сломать»: тот же Twist в `/cmd_vel` — `ros2 topic info /cmd_vel
   --verbose` даёт Publisher 1 / Subscription 0, поза не меняется.
4. Стадия «доказать»: то же имя исправлено на `/turtle1/cmd_vel` —
   Publisher 1 / Subscription 1 (turtlesim), x растёт.

## Вывод

DDS сопоставляет конечные точки по полному имени топика; совпадения типа
`geometry_msgs/msg/Twist` недостаточно. `--wait-matching-subscriptions 0`
нужен, чтобы публиковать без подписчиков (иначе `--once` ждёт их вечно).
`Ctrl+C` launch завершает turtlesim.

## Evidence

`evidence/pr02/` — build-логи, `commands.md`, `types.md`, позы и `topic info`
до / сбой / после.
