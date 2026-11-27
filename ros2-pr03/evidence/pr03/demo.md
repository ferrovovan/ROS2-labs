# ПР03 — первая нода `patrol`: демонстрация

ROS 2 Humble, контейнер `osrf/ros:humble-desktop-full`, `ROS_DOMAIN_ID=16`.
Workspace `ros2-pr03/`, пакет `src/patrol`, команда `ros2 run patrol patrol`.
Симулятор поднят launch-файлом из ПР02 (`ros2 launch turtle_bringup sim.launch.py`).

## Роль каждой части кода (`src/patrol/patrol/patrol.py`)

- **`rclpy.init()`** — инициализация DDS-среды: создаёт контекст, в котором
  узлы могут обнаруживать друг друга и обмениваться сообщениями. Одна программа — один init.
- **`PatrolNode.__init__`** — объявление участников графа: подписка на
  `/turtle1/pose`, издатель `Twist` на относительном `cmd_vel`, таймер 0.1 с.
  Подписка сохранена как поле объекта (`self.pose_sub`), иначе её могло бы собрать GC.
- **`rclpy.spin(node)`** — бесконечный цикл: ждёт готовые события (сообщения,
  таймер) и вызывает соответствующие callback'и. Без spin ни подписка, ни
  таймер не работают — инициализация сама по себе ничего не выполняет.
- **`pose_callback`** — вызывается из spin при каждом сообщении `/turtle1/pose`
  и только сохраняет позу в `self.last_pose`. Тяжёлой работы здесь нет.
- **`timer_callback`** — каждые 0.1 с публикует Twist, выбираемый чистой
  функцией `command_from_pose(self.last_pose)`: до первой позы — нулевая
  команда, затем `linear.x=0.5`, `angular.z=0.3`.
- **`Ctrl+C`** — сигнал SIGINT прерывает `spin` (`KeyboardInterrupt`/shutdown),
  `destroy_node()` и `rclpy.shutdown()` завершают процесс. Исчезновение
  издателя — не команда торможения: turtlesim останавливается только когда
  перестаёт получать ненулевые команды; здесь издатель замолкает и скорость
  гаснет за 1-2 цикла таймера (проверено: `linear_velocity=0`).

## Сборка и тесты

```console
$ colcon build --symlink-install --packages-select patrol     # exit=0, build.txt
$ ros2 run patrol patrol                                       # нода /patrol видна
$ python3 -m pytest src/patrol/test -v
4 passed, 1 skipped                                            # tests.txt
```

Тесты чистой функции: отсутствие позы → нулевой Twist; обычное сообщение →
`x=0.5, z=0.3`, прочие поля нулевые.

## Стадия «Сломать»: относительный `cmd_vel`

Запуск `ros2 run patrol patrol` без remap. Относительное имя в глобальном
namespace даёт топик `/cmd_vel` — не тот, на который подписан turtlesim:

```console
$ ros2 topic info /cmd_vel --verbose
Publisher count: 1        # patrol
Subscription count: 0     # подписчиков нет
$ ros2 topic echo /turtle1/pose --once   # два замера с интервалом 3 с
x: 5.544444561004639      # pose-broken-1.txt
x: 5.544444561004639      # pose-broken-2.txt — черепаха стоит
$ timeout 5s ros2 topic hz /turtle1/cmd_vel
exit=124                  # на нужном turtlesim-топике команд нет
```

## Стадия «Доказать»: remap

Только remap имени, код тот же:

```console
$ ros2 run patrol patrol --ros-args -r cmd_vel:=/turtle1/cmd_vel
$ ros2 topic info /turtle1/cmd_vel --verbose
Publisher count: 1        # patrol
Subscription count: 1     # turtlesim
$ timeout --signal=INT 10s ros2 topic hz /turtle1/cmd_vel
average rate: 10.000      # 74-85 сообщений, min 0.097 max 0.103 (cmd-vel-hz.txt)
$ ros2 topic echo /turtle1/pose --once
x: 5.163752079010010      # pose-fixed-1.txt
x: 7.139044761657715      # pose-fixed-2.txt через 2 с — черепаха едет
```

Измеренная частота команды 10.0 Гц совпадает с периодом таймера 0.1 с.

## Вывод

Подписка, таймер и издатель одной ноды работают в связке «pose → команда».
Относительное имя топика — та же ловушка обнаружения, что в ПР02: граф видит
издателя, но у сообщения нет адресата; `-r cmd_vel:=/turtle1/cmd_vel`
исправляет связь без изменения кода.
