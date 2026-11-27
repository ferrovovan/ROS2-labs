# GUIDE ПР05 — команды для терминала

Повтор практики: namespace `/robot_a`, QoS best_effort/reliable, запись и
replay MCAP. Все команды — для терминала, указанного в заголовке шага:
копируй и вставляй по порядку, ничего не подставляя.

Терминалы: **A** — симулятор (черепаха), **B** — launch системы и рекордер,
**C** — наблюдение. Всё внутри контейнера `pr02-humble` (он же, что в ПР02).

Устройство: `pose_relay` — подписка `/turtle1/pose` → издатель относительного
`sensor_pose` (`turtlesim/msg/Pose`) с QoS **best_effort** (VOLATILE,
keep_last, depth 10); `pose_sink` — подписчик с надёжностью из параметра
`reliability` (по умолчанию `reliable`); `course_bringup/launch/patrol.launch.py`
— аргументы `namespace` (robot_a), `record` (false), `bag_dir` (по умолчанию
`/work/ros2-pr05/evidence/pr05/bag`), `subscriber_reliability` (reliable);
ноды в `namespace=`, remap выхода patrol в `/turtle1/cmd_vel`, turtlesim
глобально; рекордер — `ExecuteProcess` под `IfCondition(record)`
(LaunchConfiguration нельзя в обычном `if`; в Humble `cmd=`, топики у
`bag record` позиционные) и пишет топик `/<namespace>/sensor_pose`, то есть
`/robot_a/sensor_pose`.

## Оглавление

- [0. Хост: Docker, X11 и окна](#0-хост-docker-x11-и-окна)
- [1. Собрать пакет (терминал B)](#1-собрать-пакет-терминал-b)
- [2. Сломать: reliable-подписчик против best_effort-издателя](#2-сломать-reliable-подписчик-против-best_effort-издателя)
- [3. Доказать: best_effort + запись MCAP](#3-доказать-best_effort--запись-mcap)
- [4. Replay с профилем QoS](#4-replay-с-профилем-qos)
- [5. Уборка](#5-уборка)

## 0. Хост: Docker, X11 и окна

Ты в терминале **хоста**, из корня репозитория `ROS2-course/`
(`cd ~/NSU/ROS2-course`). Демон и X11 нужны один раз на перезагрузку;
docker здесь без sudo.

```bash
sudo systemctl start docker          # демон Docker — каждый раз после перезагрузки
xhost +local:                        # окнам контейнеров можно рисоваться на X-сервере
```

Контейнер ПР05 — общий с ПР02–ПР06, он уже создан:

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

Один раз в контейнере — плагин mcap для rosbag2. Нужен, если `ros2 bag info`
не знает хранилище `mcap` или рекордер падает сразу при записи; стоит
поставить заранее, лишний раз apt ничего не сломает:

```bash
docker exec pr02-humble apt-get install -y ros-humble-rosbag2-storage-mcap
```

(если ответит «Unable to locate package» — сначала
`docker exec pr02-humble apt-get update`, потом повторить установку)

Окна A/B/C — по одному на каждое, всё ещё на **хосте**. Шаблон окон общий с
ПР02: внутри окна уже выполнены `source /opt/ros/humble/setup.bash`,
`export ROS_DOMAIN_ID=16`, `cd /work/ros2-pr02` и условный
`source install/setup.bash` от ПР02 — поэтому каждый блок ниже сам делает
`cd /work/ros2-pr05`:

```bash
./ros2-pr02/term.sh A
```

```bash
./ros2-pr02/term.sh B
```

```bash
./ros2-pr02/term.sh C
```

Если окно пишет «install/ нет — сначала раздел 2» — это про workspace ПР02
(пакет с черепахой): собери его в окне A один раз:

```bash
cd /work/ros2-pr02
colcon build --symlink-install --packages-select turtle_bringup
source install/setup.bash
```

Вручную (эквивалент каждого окна, если alacritty нет):

```bash
docker exec -it pr02-humble bash
```

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=16
cd /work/ros2-pr05
[ -f install/setup.bash ] && source install/setup.bash || echo "install/ нет — сначала раздел 1"
```

## 1. Собрать пакет (терминал B)

Терминал **B** (или любой из A/B/C). Сборка — каждый раз после clone/pull;
пакеты `patrol` и `course_bringup` уже лежат в `src/`.

```bash
cd /work/ros2-pr05
colcon build --symlink-install
source install/setup.bash
```

Проверка, что launch встал в пакет:

```bash
cd /work/ros2-pr05
source install/setup.bash
ros2 pkg prefix course_bringup       # .../install/course_bringup
ls "$(ros2 pkg prefix course_bringup)/share/course_bringup/launch"   # patrol.launch.py
```

Тесты пакета:

```bash
cd /work/ros2-pr05
python3 -m pytest src/patrol/test    # 10 passed, 1 skipped
```

## 2. Сломать: reliable-подписчик против best_effort-издателя

Терминал **A** — симулятор (на хосте откроется окно с черепахой):

```bash
source /work/ros2-pr02/install/setup.bash
ros2 launch turtle_bringup sim.launch.py
```

(ошибка «No such file or directory» на первой строке — не собран пакет
черепахи, выполни блок сборки ПР02 из раздела 0 и повтори).

Терминал **B** — запуск без записи (`record:=false`, `bag_dir` не нужен):

```bash
cd /work/ros2-pr05
source install/setup.bash
ros2 launch course_bringup patrol.launch.py \
  namespace:=robot_a subscriber_reliability:=reliable record:=false
```

Терминал **C** — ноды поднялись в namespace (пусто в первом запуске —
подожди пару секунд и повтори, discovery не мгновенен):

```bash
ros2 node list                # /robot_a/patrol /robot_a/pose_relay /robot_a/pose_sink /turtlesim
```

```bash
ros2 topic list | grep sensor       # среди прочего /robot_a/sensor_pose — топик существует
```

```bash
timeout 3s ros2 topic echo /robot_a/sensor_pose --qos-reliability reliable --once ; echo exit=$?   # exit=124
```

Ожидание: тишина и `exit=124` — топик виден, но ни одно сообщение не
доставляется: издатель `pose_relay` отдаёт best_effort, а эхо просит
reliable.

Терминал **B** — в логе запущенного launch (скроллинг окна, печатать ничего
не надо) через пару секунд после старта видны предупреждения:

```text
[pose_sink-2] [WARN] ... [robot_a.pose_sink]: New publisher discovered on topic 'sensor_pose', offering incompatible QoS. No messages will be received from it. Last incompatible policy: RELIABILITY
[pose_relay-1] [WARN] ... [robot_a.pose_relay]: New subscription discovered on topic 'sensor_pose', requesting incompatible QoS. No messages will be sent to it. Last incompatible policy: RELIABILITY
```

Это не поломка — сам опыт: DDS сопоставляет конечные точки по QoS,
reliable-подписчик несовместим с best_effort-издателем.

## 3. Доказать: best_effort + запись MCAP

Терминал **B**: `Ctrl+C` (остановить launch), подождать 3–5 секунд — и
сначала обязательно очистить каталог bag: рекордер отказывается писать в
существующий каталог (умирает с exit 1, а launch это молча прячет):

```bash
rm -rf /tmp/pr05-bag
```

Затем запуск с правильной надёжностью и записью:

```bash
cd /work/ros2-pr05
source install/setup.bash
ros2 launch course_bringup patrol.launch.py \
  namespace:=robot_a subscriber_reliability:=best_effort record:=true bag_dir:=/tmp/pr05-bag
```

В логе B теперь `pose_sink subscribing with best_effort` и бегут строки
`pose x=... y=...` — позы приходят. Дай поработать 10–15 секунд, чтобы в bag
накопились сотни сообщений, и останови `Ctrl+C` в **B** (launch гасит и
рекордер). Трейсbacks после Ctrl+C — безвредный шум rclpy, ноды всё равно
завершились.

Терминал **C** — поза доходит до наблюдателя:

```bash
timeout 3s ros2 topic echo /robot_a/sensor_pose --qos-reliability best_effort --once ; echo exit=$?   # поза, exit=0
```

Через несколько секунд после остановки launch — проверка записи (каталог
bag — абсолютный, но блок с `cd` для единообразия окна):

```bash
cd /work/ros2-pr05
source install/setup.bash
ros2 bag info /tmp/pr05-bag
```

Ожидаемое (размер и число сообщений зависят от того, сколько секунд
крутился рекордер):

```text
Files:             bag_0.mcap
Bag size:          десятки KiB
Storage id:        mcap
Duration:          ...s
Start:             ...
End:               ...
Messages:          сотни
Topic information: Topic: /robot_a/sensor_pose | Type: turtlesim/msg/Pose | Count: сотни | Serialization Format: cdr
```

Важны `Storage id: mcap` и единственный топик `/robot_a/sensor_pose`.

## 4. Replay с профилем QoS

Терминал **B** — повтор записи с профилем QoS из файла
`config/qos-overrides.yaml` (в нём `/robot_a/sensor_pose` задан best_effort):

```bash
cd /work/ros2-pr05
source install/setup.bash
ros2 bag play /tmp/pr05-bag --loop \
  --qos-profile-overrides-path /work/ros2-pr05/config/qos-overrides.yaml
```

В логе игрока — строка `Overriding QoS profile for topic /robot_a/sensor_pose`
(а если окно без TTY — ещё `stdin is not a terminal device. Keyboard
handling disabled`, это безвредно: клавиатура игрока просто не нужна).
Проигрывание бесконечное (`--loop`) — останови `Ctrl+C` перед разделом 5.

Терминал **C** — повтор проверяет тот же контракт профилей:

```bash
timeout 3s ros2 topic echo /robot_a/sensor_pose --qos-reliability reliable --once ; echo exit=$?   # exit=124
```

```bash
timeout 3s ros2 topic echo /robot_a/sensor_pose --qos-reliability best_effort --once ; echo exit=$?   # поза, exit=0
```

Во время первой проверки игрок в **B** сам напечатает
`... requesting incompatible QoS ... RELIABILITY_QOS_POLICY` — то же самое
несовпадение, только глазами игрока: MCAP хранит сообщения, но не
аргументы запуска, и профиль на replay задаётся файлом overrides.

## 5. Уборка

`Ctrl+C` в **B** (replay, если ещё идёт) и в **A** (launch симулятора), окна
можно закрыть. На **хосте**:

```bash
docker stop pr02-humble
```

```bash
xhost -local:
```
