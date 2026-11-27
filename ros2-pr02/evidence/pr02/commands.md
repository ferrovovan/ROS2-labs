# ПР02 — команды и наблюдения

Все команды выполнены в контейнере `osrf/ros:humble-desktop-full` (digest
`sha256:1db1e4e941d4f77fab55bcd479158a75273329335e86ec468bff280859e8178c`),
ROS 2 Humble, `ROS_DOMAIN_ID=16`. Workspace — корень `ros2-pr02/`,
пакет `src/turtle_bringup`.

## Разбор трёх команд Linux

### 1. `pwd`

```console
$ pwd
/work/ros2-pr02
```

Показывает текущий рабочий каталог. Нужно было убедиться, что workspace —
корень репозитория практики, а не домашний каталог: `colcon` собирает пакет
из каталога, где запущен, и `install/setup.bash` ищется относительно него.
Результат: нахожусь в `/work/ros2-pr02` (внутри контейнера тот же репозиторий
смонтирован в `/work`).

### 2. `ls -a`

```console
$ ls -a
.  ..  .gitignore  build  evidence  install  log  src
```

Список файлов, включая скрытые (начинаются с `.`). Так проверили, что
`.gitignore` создан и что рядом появились `build/`, `install/`, `log/` —
артефакты `colcon`, которые в Git не попадают.

### 3. `grep`

```console
$ ros2 topic info /cmd_vel --verbose | grep 'count'
Publisher count: 1
Subscription count: 0
```

Фильтрует вывод по подстроке. В опыте «сломать» оставило в выводе только
строки о числе конечных точек: издатель на `/cmd_vel` есть, подписчика нет.

## `>` против `|`, `source` против запуска программы

- `colcon build 2>&1 | tee evidence/pr02/build.txt` — конвейер `|` передаёт
  stdout первой команды на stdin второй: `tee` одновременно печатает лог
  в терминал и пишет его в файл. `2>&1` дописывает stderr туда же.
- `ros2 topic echo /turtle1/pose --once > pose.txt` — перенаправление `>`
  записывает stdout в файл и **затирает** его прежнее содержимое; в терминале
  ничего не видно, второй команды в конвейере нет.
- `source install/setup.bash` выполняет файл в текущей оболочке: его
  `export` (PUTH, AMENT_PREFIX_PATH) остаются в моём терминале. Запуск новой
  программы (`./script.sh`, `ros2 launch`) — отдельный процесс, его окружение
  в мой терминал не попадает; поэтому `source` нужен в каждом новом терминале.

## Сборка и обнаружение пакета

```console
$ ros2 pkg create --build-type ament_python --license Apache-2.0 \
    turtle_bringup --dependencies launch launch_ros turtlesim
$ colcon build --symlink-install --packages-select turtle_bringup   # → build-empty.txt, exit=0
$ source install/setup.bash
$ ros2 pkg prefix turtle_bringup
/work/ros2-pr02/install/turtle_bringup
$ ros2 node list --no-daemon --spin-time 2        # пусто
```

Собранный пакет найден в `install/` workspace, но нод нет: сборка и `source`
только устанавливают файлы, процессы не запускают.

После добавления `launch/sim.launch.py` и записи в `data_files`:

```console
$ colcon build --symlink-install --packages-select turtle_bringup   # → build.txt, exit=0
$ ls "$(ros2 pkg prefix turtle_bringup)/share/turtle_bringup/launch"
sim.launch.py
$ python3 -m py_compile src/turtle_bringup/launch/sim.launch.py     # OK
```

Файл в `src/` ещё не ресурс: он становится установленным только после сборки.

## Запуск launch и остановка

Терминал A:

```console
$ ros2 launch turtle_bringup sim.launch.py
[... turtlesim_node-1] ...   # открывается окно с черепахой
```

Терминал C: `ros2 node list --no-daemon --spin-time 2` → `/turtlesim`.
`Ctrl+C` в A завершает и turtlesim (проверено: после SIGINT launch-процесса
оба процесса исчезают из `ps`).

## Команда → движение (стадия «Собрать»)

```console
$ ros2 topic echo /turtle1/pose --once          # до
x: 5.544444561004639  y: 5.544444561004639  theta: 0.0
$ ros2 topic pub --once /turtle1/cmd_vel geometry_msgs/msg/Twist \
    '{linear: {x: 1.0}, angular: {z: 0.5}}'
$ ros2 topic echo /turtle1/pose --once          # после (pose-after-once.txt)
x: 6.509308815002441  y: 5.796990871429443  theta: 0.5040000081062317
```

Ожидалось: движение вперёд и поворот против часовой стрелки (x+, z+ angular).
Фактически x и y выросли, theta 0 → 0.504 рад. `linear_velocity=0` — одна
публикация не даёт непрерывного движения, turtlesim остановился сам.

## Сбой имени и исправление (до / сбой / после)

Тот же Twist отправлен в `/cmd_vel`:

```console
$ ros2 topic pub --rate 1 --wait-matching-subscriptions 0 /cmd_vel \
    geometry_msgs/msg/Twist '{linear: {x: 1.0}, angular: {z: 0.5}}'
```

| Топик | Publisher | Subscription |
| --- | --- | --- |
| `/cmd_vel` (сбой) | 1 (`_ros2cli_*`) | **0** |
| `/turtle1/cmd_vel` (сбой) | 0 | 1 (`turtlesim`) |

Поза во время работы ошибочного издателя не менялась три замера подряд
(`pose-broken.txt`, x=6.509...). Исправлено **только** имя топика:

```console
$ ros2 topic pub --rate 1 --wait-matching-subscriptions 0 /turtle1/cmd_vel ...
$ ros2 topic info /turtle1/cmd_vel --verbose | grep count
Publisher count: 1
Subscription count: 1
```

Поза меняется (x: 4.44 → 4.94 за 2 с, `pose-fixed-1/2.txt`), после `Ctrl+C`
издателя — `linear_velocity=0` (`pose-stopped.txt`).

## Почему правильного типа недостаточно

DDS доставляет сообщения только между конечными точками с **одинаковым полным
именем топика** и совместимым QoS. Тип `geometry_msgs/msg/Twist` у обеих сторон
совпадал, но `/cmd_vel` и `/turtle1/cmd_vel` — разные топики: издатель
обнаружен графом, однако его подписчика нет, и команда никуда не приходит.
Исправление полного имени восстановило доставку без изменения кода и типов.
