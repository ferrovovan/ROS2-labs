# GUIDE ПР02 — команды для терминала

Повтор практики: пакет `turtle_bringup`, запуск turtlesim через launch,
доставка команды `ros2 topic pub`. Все команды здесь — для **человека**:
копируй и вставляй по порядку в указанное окно. Агентские обходы — в
корневом `AGENTS.md`, этот файл всегда остаётся человеческим.

Терминалы: **A** — launch симулятора, **B** — издатель команд,
**C** — наблюдение.

## Оглавление

- [0. Хост: Docker и X11 (один раз, ты в терминале хоста)](#0-хост-docker-и-x11-один-раз)
- [1. Контейнер (ты в терминале хоста, из корня репозитория)](#1-контейнер)
- [2. Собрать пакет (терминал A)](#2-собрать-пакет)
- [3. Команда черепахе (B публикует, C смотрит)](#3-команда-черепахе)
- [4. Сломать: команда не в тот топик](#4-сломать-команда-не-в-тот-топик)
- [5. Доказать: исправить только имя](#5-доказать-исправить-только-имя)
- [6. Уборка](#6-уборка)

## 0. Хост: Docker и X11 (один раз)

Ты в терминале **хоста**. Разблокировка docker нужна один раз (после её —
перезайти в сессию); дальше достаточно первых и последней команд:

```bash
sudo systemctl start docker          # демон Docker — каждый раз после перезагрузки
sudo usermod -aG docker $USER        # docker без sudo — один раз, затем перезаход в сессию
xhost +local:                        # окнам контейнеров можно рисоваться на X-сервере
```

## 1. Контейнер

Ты в терминале **хоста**, из корня репозитория `ROS2-course/`
(`cd ~/NSU/ROS2-course`). Обычный `docker` без sudo (после шага 0).

```bash
docker start pr02-humble
```

Создание — **только если предыдущая команда ответила ошибка** «No such
container» (контейнера ещё никогда не было). Команду ниже не запускать,
если `docker start` сработал:

```bash
docker run -d --name pr02-humble \
  -e ROS_DOMAIN_ID=16 -e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \
  -v "$PWD:/work" -w /work osrf/ros:humble-desktop-full sleep infinity
```

Окна A/B/C — по одному на каждое, всё ещё на **хосте**. Внутри окна уже
выполнены `source` и `cd /work/ros2-pr02`:

```bash
./ros2-pr02/term.sh A
```

```bash
./ros2-pr02/term.sh B
```

```bash
./ros2-pr02/term.sh C
```

Если на свежем клоне окно пишет «install/ нет — сначала раздел 2» — это
нормально: собери пакет в окне A (раздел 2), а в B и C выполни
`source install/setup.bash` после сборки.

Вручную (эквивалент каждого окна, если alacritty нет):

```bash
docker exec -it pr02-humble bash
```

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=16
cd /work/ros2-pr02
[ -f install/setup.bash ] && source install/setup.bash || echo "install/ нет — сначала раздел 2"
```

## 2. Собрать пакет

Терминал **A** (или любой из A/B/C). Сборка — каждый раз после clone/pull;
создание пакета — только при первой сборке.

Создание пакета (`ros2 pkg create` кладёт пакет в текущий каталог — идти
нужно в `src/`; в этом репозитории пакет уже есть — блок ниже можно вставить
целиком, он ничего не сломает):

```bash
mkdir -p src evidence/pr02
(cd src && ros2 pkg create --build-type ament_python --license Apache-2.0 \
  turtle_bringup --dependencies launch launch_ros turtlesim) || true   # «already exists» — ок
cd /work/ros2-pr02
```

При первой сборке вручную: в `setup.py` добавить `from glob import glob` и
в `data_files` строку
`('share/'+package_name+'/launch', glob('launch/*.launch.py'))`.

Сборка (в `/work/ros2-pr02`):

```bash
colcon build --symlink-install --packages-select turtle_bringup
source install/setup.bash
```

Проверка, что launch встал в пакет:

```bash
ros2 pkg prefix turtle_bringup                    # .../install/turtle_bringup
ls "$(ros2 pkg prefix turtle_bringup)/share/turtle_bringup/launch"   # sim.launch.py
```

Запуск симулятора (A) — на хосте открывается окно с черепахой:

```bash
ros2 launch turtle_bringup sim.launch.py
```

Окно A занято launch'ем — проверки ниже делай в **C**:

```bash
ros2 node list                # /turtlesim
ros2 topic echo /turtle1/pose --once      # до команды, x ≈ 5.54
```

## 3. Команда черепахе

Терминал **B**:

```bash
ros2 topic pub --once /turtle1/cmd_vel geometry_msgs/msg/Twist '{linear: {x: 1.0}, angular: {z: 0.5}}'
```

Терминал **C** — поза изменилась (x 5.54→6.51, theta 0→0.50):

```bash
ros2 topic echo /turtle1/pose --once
```

## 4. Сломать: команда не в тот топик

Терминал **B** (издатели команд из раздела 3 к этому моменту уже
завершились сам — `--once`):

```bash
ros2 topic pub --rate 1 --wait-matching-subscriptions 0 /cmd_vel \
  geometry_msgs/msg/Twist '{linear: {x: 1.0}, angular: {z: 0.5}}'
```

Этот издатель работает бесконечно — оставь окно B крутиться до раздела 5.

Терминал **C** — издатель есть, подписчика нет, поза стоит на месте:

```bash
ros2 topic info /cmd_vel --verbose          # Publisher count: 1, Subscription count: 0
```

```bash
ros2 topic info /turtle1/cmd_vel --verbose  # Publisher count: 0, Subscription count: 1
```

```bash
ros2 topic echo /turtle1/pose --once        # замер 1
```

```bash
ros2 topic echo /turtle1/pose --once        # замер 2, сразу после — x не меняется
```

## 5. Доказать: исправить только имя

Терминал **B**: `Ctrl+C` у сломанного издателя, затем:

```bash
ros2 topic pub --rate 1 --wait-matching-subscriptions 0 /turtle1/cmd_vel \
  geometry_msgs/msg/Twist '{linear: {x: 1.0}, angular: {z: 0.5}}'
```

Терминал **C**:

```bash
ros2 topic info /turtle1/cmd_vel --verbose  # Publisher count: 1, Subscription count: 1
```

```bash
ros2 topic echo /turtle1/pose --once        # замер 1
```

```bash
ros2 topic echo /turtle1/pose --once        # замер 2 — x растёт, черепаха едет
```

Причина: DDS сопоставляет конечные точки по полному имени топика, одного
совпадения типа мало. `--wait-matching-subscriptions 0` публикует и без
подписчиков (с `--once` команда ждала бы их).

Примечание: после раздела 3 черепаха движется по окружности, поэтому
абсолютный x между разделами может «прыгать» — смотришь рост x между
двумя замерами подряд, как написано.

## 6. Уборка

`Ctrl+C` в A (launch) и B (издатель), затем на хосте:

```bash
docker stop pr02-humble            # или docker rm -f pr02-humble
```

```bash
xhost -local:
```
