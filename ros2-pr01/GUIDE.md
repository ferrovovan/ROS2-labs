# GUIDE ПР01 — команды для терминала

Пошаговый повтор опыта ПР01: граф turtlesim, домены `ROS_DOMAIN_ID`, изоляция.
Три роли — в **отдельных контейнерах** со своими именами: `pr01-sim`
(симулятор), `pr01-teleop` (управление), `pr01-obs` (наблюдение). Все docker-
команды — через `sudo`, как их вводит пользователь; никаких переопределений
переменных окружения для доступа к Docker и никаких монтирований `/tmp`:
симулятор работает без окна (`QT_QPA_PLATFORM=offscreen`), движение черепахи
видно по `/turtle1/pose`. Вариант с окном на X-сервере описан в README.

Команды даны для ROS 2 **Humble** (образ `osrf/ros:humble-desktop-full`) —
то, что реально прогонялось. Отличия от README (он про Lyrical): тип сообщения
в `ros2 topic echo` вторым аргументом не принимается, поэтому для проверки
доставки с явным типом используется `pose_probe.py` из этого каталога.

## 0. Подготовка (один раз)

```bash
sudo systemctl start docker
```

## 1. Три контейнера — каждой роли своя команда

Все три — из каталога ros2-pr01/ (он попадёт в контейнер как /work, там лежит
`pose_probe.py`):

```bash
sudo docker run -d --name pr01-sim \
  -e ROS_DOMAIN_ID=16 -e QT_QPA_PLATFORM=offscreen \
  -v "$PWD:/work" -w /work \
  osrf/ros:humble-desktop-full sleep infinity

sudo docker run -d --name pr01-teleop \
  -e ROS_DOMAIN_ID=16 \
  -v "$PWD:/work" -w /work \
  osrf/ros:humble-desktop-full sleep infinity

sudo docker run -d --name pr01-obs \
  -e ROS_DOMAIN_ID=16 \
  -v "$PWD:/work" -w /work \
  osrf/ros:humble-desktop-full sleep infinity
```

В каждое окно — exec в **свой** контейнер:

```bash
sudo docker exec -it pr01-sim bash        # окно A
sudo docker exec -it pr01-teleop bash     # окно B
sudo docker exec -it pr01-obs bash        # окно C
```

В **каждом** окне:

```bash
source /opt/ros/humble/setup.bash
cd /work
```

Домен 16 уже задан при запуске контейнеров — дополнительно экспортировать его
в окнах A и C не нужно (в B он понадобится только на стадии «сломать»).

Вариант с окном на X-сервере в **одном** контейнере (тот же опыт, что в README
репозитория): `docker run -d --name pr01-humble -e ROS_DOMAIN_ID=16 -e DISPLAY
-v /tmp/.X11-unix:/tmp/.X11-unix -v "$PWD:/work" -w /work
osrf/ros:humble-desktop-full sleep infinity`, затем три окна
`./term.sh A|B|C` (`alacritty -e docker exec -it pr01-humble bash`); роли
A/B/C — те же, что ниже.

## 2. Стадия «Собрать»

Окно A — симулятор (окна не будет, это headless-режим):

```bash
ros2 run turtlesim turtlesim_node
```

Окно B — управление стрелками (фокус держать в этом окне):

```bash
ros2 run turtlesim turtle_teleop_key
```

Окно C — осмотр графа (движение черепахи видно по росту x в позе):

```bash
ros2 node list --no-daemon --spin-time 3        # /turtlesim, /teleop_turtle
ros2 topic list -t                              # /turtle1/pose [turtlesim/msg/Pose], /turtle1/cmd_vel [geometry_msgs/msg/Twist]
ros2 node info /turtlesim
ros2 topic type /turtle1/pose                   # turtlesim/msg/Pose
ros2 topic echo /turtle1/pose --once
ros2 topic hz /turtle1/pose                     # ~62.5 Гц, остановит Ctrl+C
```

## 3. Стадия «Сломать»

Окно B: `Ctrl+C`, затем сменить домен и перезапустить teleop:

```bash
export ROS_DOMAIN_ID=17
ros2 run turtlesim turtle_teleop_key
```

Стрелки больше не двигают черепаху. Окно C — проверки в домене 17:

```bash
export ROS_DOMAIN_ID=17
ros2 node list --no-daemon --spin-time 3        # только /teleop_turtle, /turtlesim не видно
timeout 5s python3 pose_probe.py; echo exit=$?  # exit=124 — поза не приходит
timeout 5s ros2 topic echo /turtle1/cmd_vel --once
```

Независимая проверка неподвижности из домена симулятора (префикс действует
только на эту команду, текущий домен C остаётся 17):

```bash
ROS_DOMAIN_ID=16 ros2 topic echo /turtle1/pose --once   # координаты не меняются
```

## 4. Стадия «Доказать»

Окно B: `Ctrl+C`, вернуть домен и перезапустить teleop:

```bash
export ROS_DOMAIN_ID=16
ros2 run turtlesim turtle_teleop_key
```

Стрелки снова работают (x в позе растёт). Окно C — тот же тест:

```bash
export ROS_DOMAIN_ID=16
ros2 node list --no-daemon --spin-time 3        # /teleop_turtle и /turtlesim
timeout 5s python3 pose_probe.py; echo exit=$?  # поза получена, exit=0
```

## 5. Причина сбоя

`ROS_DOMAIN_ID` задаёт область обнаружения DDS-участников и читается при запуске
ноды: teleop в домене 17 не видит граф домена 16. Симулятор и ROS менять не
нужно — достаточно перезапустить teleop в исходном домене.

## 6. Уборка

Остановить ноды — `Ctrl+C` в окнах A и B, затем:

```bash
sudo docker rm -f pr01-sim pr01-teleop pr01-obs
```

## 7. Топик vs сервис vs экшен

Все три — способы обмена сообщениями между нодами, различаются моделью
взаимодействия.

**Топик** — асинхронная потоковая передача «один или много издателей →
ноль или много подписчиков». Отправитель не знает и не ждёт получателя;
ответа нет. Данные, которые меняются во времени и нужны многим.

**Сервис** — синхронный запрос-ответ «один сервер ↔ клиент». Клиент ждёт
ответа; вызов либо выполнен, либо нет. Подходит для коротких операций,
важных однократно, а не текущих непрерывно.

**Экшен (action)** — то же, что сервис, но для **долгих** задач: клиент
отправляет цель (goal), сервер periodically шлёт обратную связь (feedback),
клиент может **отменить** (cancel) и получить итог (result). Поверх
топиков+сервисов.

### Примеры из turtlesim (этот опыт)

| Сущность | Имя | Тип | Смысл |
| --- | --- | --- | --- |
| топик | `/turtle1/cmd_vel` | `geometry_msgs/msg/Twist` | поток команд скорости (стрелки teleop) |
| топик | `/turtle1/pose` | `turtlesim/msg/Pose` | поток текущего состояния черепахи |
| сервис | `/clear` | `std_srvs/srv/Empty` | стёрть след — короткое «сделай и ответь» |
| сервис | `/spawn` | `turtlesim/srv/Spawn` | создать черепашку, дождаться её имени |
| экшен | `/turtle1/rotate_absolute` | `turtlesim/action/RotateAbsolute` | повернуть к углу: цель, feedback (текущая дельта), отмена, итог |

Проверка из терминала:

```bash
ros2 topic info /turtle1/cmd_vel
ros2 service call /clear std_srvs/srv/Empty '{}'
ros2 action send_goal /turtle1/rotate_absolute turtlesim/action/RotateAbsolute \
  '{theta: 1.57}' --feedback      # Ctrl+C — отмена цели
```

### Когда что в робототехнике

- **Топик** — сенсоры и состояние: `/scan` (лидар), `/camera/image_raw`,
  `/odom`, `/tf`, `/cmd_vel`; а также команды с постоянной частотой, где
  свежее значение заменяет старое (джойстик, дельта-команды контроллера).
- **Сервис** — конфигурация и короткие атомарные действия: включить
  датчик, калибровка, включить/выключить захват, запрос карты
  (`/static_map` у map_server), сброс одометрии.
- **Экшен** — долгие задачи с прогрессом и отменой: навигация к цели
  (navigate_to_pose в Nav2: feedback — остающаяся дистанция, cancel —
  новая цель), перемещение манипулятора (FollowJointTrajectory), сканирование
  комнаты. Правило: нужен прогресс/отмена — экшен; короткий однократный
  вызов — сервис; поток повторяющихся данных — топик.
