# ПР03. Нода patrol: подписка + таймер + издатель, ловушка относительного имени

Workspace — `ros2-pr03/` (пакет `src/patrol`), контейнер `pr02-humble`,
домен 12; turtlesim поднят launch-файлом из ПР02. Команды повторения —
[GUIDE.md](GUIDE.md). Прогнано заново 20.11.2026: полный цикл зелёный.

## Что сделано

Нода `patrol` (`patrol/patrol.py`):

- подписка на `/turtle1/pose` — callback только сохраняет `self.last_pose`
  (подписка сохранена полем объекта, иначе GC её уничтожит);
- таймер 0.1 с публикует Twist из **чистой** функции `command_from_pose`:
  нет позы → нулевая команда, есть → `linear.x=0.5, angular.z=0.3`;
- издатель — **относительное** имя `cmd_vel`.

`python3 -m pytest src/patrol/test` — 4 passed (чистая функция тестуется без ROS).

## Стадии

- **Сломать** (запуск без remap): издатель patrol — на `/cmd_vel`:
  `ros2 topic info /cmd_vel --verbose` → Publisher 1 / Subscription 0;
  `timeout 5s ros2 topic hz /turtle1/cmd_vel` → exit=124 (на нужном топике
  тишина); два замера позы — координаты не меняются.
- **Доказать** (`ros2 run patrol patrol --ros-args -r cmd_vel:=/turtle1/cmd_vel`):
  `ros2 topic info /turtle1/cmd_vel --verbose` → Publisher 1 / Subscription 1
  (turtlesim); `ros2 topic hz` → average rate 10.0 Гц; x в позе растёт.

## Вывод

Относительное имя топика — та же ловушка обнаружения, что в ПР02: граф видит
издателя, но не того, кого нужно; remap чинит связь без правки кода.
`Ctrl+C` (SIGINT) завершает spin корректно; прощание процесса — не команда
торможения, turtlesim просто перестаёт получать команды.

## Evidence

`evidence/pr03/` — `demo.md`, `tests.txt`, `build.txt`, topic info и позы
до/сбой/после, замер hz.
