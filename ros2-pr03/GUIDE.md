# GUIDE ПР03 — команды для терминала

Повтор практики: нода `patrol` (подписка + таймер + издатель), чистая функция
`command_from_pose` с тестами и ловушка относительного имени `cmd_vel`.
Все команды — для терминала, указанного в заголовке шага: копируй и вставляй
по порядку, ничего не подставляя.

Терминалы: **A** — turtlesim, **B** — patrol, **C** — наблюдение. Все три —
внутри контейнера `pr02-humble`: тот же контейнер и те же окна, что в ПР02;
нужный workspace каждой командой задан явно, внутри блоков ниже.

## Оглавление

- [0. Хост: Docker и X11 (один раз)](#0-хост-docker-и-x11-один-раз)
- [1. Терминалы A, B и C](#1-терминалы-a-b-и-c)
- [2. Собрать пакет patrol](#2-собрать-пакет-patrol)
- [3. Запуск](#3-запуск)
- [4. Сломать: patrol без remap](#4-сломать-patrol-без-remap)
- [5. Доказать: remap без правки кода](#5-доказать-remap-без-правки-кода)
- [6. Уборка](#6-уборка)

## 0. Хост: Docker и X11 (один раз)

Ты в терминале **хоста**. Docker в этих сессиях работает без sudo
(`usermod -aG docker` сделан раньше), контейнер `pr02-humble` уже создан —
для ПР02–ПР06 используется он, нужен только старт:

```bash
sudo systemctl start docker          # демон Docker — каждый раз после перезагрузки
xhost +local:                        # окна контейнеров могут рисоваться на X — нужно для окна с черепахой
docker start pr02-humble             # поднять готовый контейнер
```

Создание контейнера не требуется. `docker run` не запускать; если `docker start`
ответил «No such container» — см. `ros2-pr02/GUIDE.md`, раздел 1.

## 1. Терминалы A, B и C

Ты в терминале **хоста**, из корня репозитория `ROS2-course/`
(`cd ~/NSU/ROS2-course`). По одному окну на каждую букву:

```bash
./ros2-pr02/term.sh A
```

```bash
./ros2-pr02/term.sh B
```

```bash
./ros2-pr02/term.sh C
```

Заголовки окон — `PR02 A/B/C`: это косметика, для ПР03 те же окна и тот же
контейнер. Внутри каждого окна уже выполнены `source /opt/ros/humble/setup.bash`,
`export ROS_DOMAIN_ID=16`, `cd /work/ros2-pr02` и условный
`source install/setup.bash`; строка «install/ нет — …» в свежем окне —
подсказка про workspace ПР02, для ПР03 она не важна. Каждый запускаемый блок
этого GUIDE сам делает `cd` в нужный workspace и `source install/setup.bash`,
поэтому вставлять блоки можно в любое из трёх окон.

Вручную (если alacritty нет) — подключение к тому же контейнеру с хоста:

```bash
docker exec -it pr02-humble bash
```

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=16
cd /work/ros2-pr02
[ -f install/setup.bash ] && source install/setup.bash || echo "workspace ПР02 не собран — для ПР03 не важно"
```

`source /opt/ros/humble/setup.bash` — обязательно первым: в нём лежат плагины
`ament_*`, без него pytest из раздела 2 падает с `ModuleNotFoundError`.

## 2. Собрать пакет patrol

Ты в терминале **B** (или любой из A/B/C). Сборка — каждый раз после
clone/pull; создание пакета — только при первой сборке.

Создание пакета (`ros2 pkg create` кладёт пакет в текущий каталог, а не в
`src/` — поэтому subshell с `cd`; в этом репозитории пакет уже есть — блок
можно вставить целиком, он ничего не сломает):

```bash
mkdir -p /work/ros2-pr03/src
(cd /work/ros2-pr03/src && ros2 pkg create --build-type ament_python --node-name patrol patrol \
  --dependencies rclpy geometry_msgs) || true   # «already exists» — ок
```

Созданный вручную пакет дополнительно требует `<depend>turtlesim</depend>`
в `package.xml` (код импортирует `turtlesim.msg`) — в этом репозитории он уже
прописан, ничего добавлять не нужно.

Нода `patrol/patrol.py`: подписка на `/turtle1/pose` — callback только
сохраняет `self.last_pose` (подписка сохранена как поле объекта, иначе её
соберёт GC); таймер 0.1 с публикует Twist из чистой функции
`command_from_pose`: нет позы → нулевая команда, есть → `linear.x=0.5,
angular.z=0.3`; издатель — относительное имя `cmd_vel` (это будущая ловушка
раздела 4). Код в этом репозитории уже готов, вставлять и править нечего.

Сборка:

```bash
cd /work/ros2-pr03
colcon build --symlink-install --packages-select patrol
source install/setup.bash
```

Тесты:

```bash
cd /work/ros2-pr03 && source install/setup.bash
python3 -m pytest src/patrol/test -v    # 4 passed, 1 skipped
```

`1 skipped` — в докер-образе нет copyright-модуля, pytest скипает
`test_copyright`, это норма. Если pytest падает с
`ModuleNotFoundError: ament_pep257` — в этом окне не выполнен
`source /opt/ros/humble/setup.bash`; закрой окно и открой заново командой из
раздела 1.

## 3. Запуск

Ты в терминале **A** — симулятор, на хосте откроется окно с черепахой:

```bash
ros2 run turtlesim turtlesim_node
```

Второй вариант симулятора вместо команды выше — launch из ПР02 (нужен
собранный workspace ПР02 — как его собрать, в `ros2-pr02/GUIDE.md`,
раздел 2):

```bash
cd /work/ros2-pr02 && source install/setup.bash
ros2 launch turtle_bringup sim.launch.py
```

Ты в терминале **B** — patrol. Окно B должно крутиться этим процессом до
раздела 5 (`Ctrl+C` только там):

```bash
cd /work/ros2-pr03 && source install/setup.bash
ros2 run patrol patrol
```

Ты в терминале **C** — видно оба узла:

```bash
ros2 node list          # /patrol и /turtlesim
```

Свежезапущенная нода появляется в `node list` несколько секунд (DDS discovery)
— если `/patrol` не видно, повтори ту же команду.

## 4. Сломать: patrol без remap

Ты в терминале **C**. В окне B крутится `patrol` из раздела 3, запущенный БЕЗ
remap — это и есть «сломанное» состояние. Издатель живёт ровно до `Ctrl+C` в
своём окне, поэтому здесь нужен именно текущий запущенный patrol без remap:
если до этого гонял вариант с remap — сначала `Ctrl+C` в B и перезапуск из
раздела 3. Издатель patrol ушёл на топик `/cmd_vel`, где подписчиков нет:

```bash
ros2 topic info /cmd_vel --verbose      # Publisher count: 1 (patrol), Subscription count: 0
```

```bash
ros2 topic echo /turtle1/pose --once    # замер 1 (у свежей черепахи x ≈ 5.54)
```

```bash
ros2 topic echo /turtle1/pose --once    # замер 2 — x не изменился, черепаха стоит
```

```bash
timeout 5s ros2 topic hz /turtle1/cmd_vel; echo exit=$?   # ни одной строки average rate за 5 с, exit=124
```

Ожидаемое: ни одной строки `average rate` за 5 с и `exit=124` — `hz` так и не
дождался сообщений на нужном turtlesim-топике, а `timeout` его прервал.

## 5. Доказать: remap без правки кода

Ты в терминале **B**: `Ctrl+C` у patrol, затем тот же запуск, но с remap:

```bash
cd /work/ros2-pr03 && source install/setup.bash
ros2 run patrol patrol --ros-args -r cmd_vel:=/turtle1/cmd_vel
```

Ты в терминале **C**:

```bash
ros2 topic info /turtle1/cmd_vel --verbose   # Publisher count: 1 (patrol), Subscription count: 1 (turtlesim)
```

```bash
timeout 5s ros2 topic hz /turtle1/cmd_vel; echo exit=$?   # average rate: ~10.0 Гц, exit=124
```

Здесь тоже `exit=124` — это нормально: `ros2 topic hz` не завершается сам,
и `timeout` глушит его через 5 с с кодом 124 в любом случае. Смотрим не на
код, а на `average rate: ~10.0` (период таймера patrol — 0.1 с).

```bash
ros2 topic echo /turtle1/pose --once    # замер 1
```

```bash
ros2 topic echo /turtle1/pose --once    # замер 2 — x растёт, черепаха едет
```

Причина: относительное имя `cmd_vel` в корневом namespace раскрылось в
`/cmd_vel`, где подписчика нет — DDS сопоставляет конечные точки по полному
имени топика. `-r cmd_vel:=/turtle1/cmd_vel` чинит связь без изменения кода.
После `Ctrl+C` в B черепаха ещё чуть-чуть доезжает: издатель просто замолкает,
а turtlesim гасит скорость за 1–2 цикла после последнего сообщения — это не
забытый второй издатель где-то в другом окне.

## 6. Уборка

`Ctrl+C` в B (patrol) и A (turtlesim или launch), затем ты в терминале
**хоста**:

```bash
docker stop pr02-humble
```

```bash
xhost -local:
```
