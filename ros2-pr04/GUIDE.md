# GUIDE ПР04 — команды для терминала

Повтор практики: параметры `linear_speed` (0..1), `turn_rate` (−1..1),
`publish_hz` (1..30) в ноде `patrol` с валидацией и пересозданием таймера.
Workspace — копия пакета `patrol` из ПР03, доработанная: `parameters_callback`
(через `add_on_set_parameters_callback`) вызывает чистую `valid_publish_hz`
**до** любого изменения состояния; при успехе старый таймер `cancel() +
destroy()`, новый — с периодом `1/hz`, двух таймеров не остаётся.

Все команды — для терминала, указанного в заголовке шага: копируй и вставляй
по порядку, ничего не подставляя. Внутри окон A/B/C окружение уже подготовлено.

Терминалы: **A** — turtlesim, **B** — patrol (он же лог ноды, см. разделы 4–5),
**C** — наблюдение. Всё внутри контейнера `pr02-humble`.

## Оглавление

- [0. Хост: Docker и X11 (один раз)](#0-хост-docker-и-x11-один-раз)
- [1. Окна A/B/C](#1-окна-abc)
- [2. Собрать и запустить patrol](#2-собрать-и-запустить-patrol)
- [3. Проверка частоты живьём](#3-проверка-частоты-живьём)
- [4. Сломать: отключить проверку](#4-сломать-отключить-проверку)
- [5. Доказать: откатить правку](#5-доказать-откатить-правку)
- [6. Сервис и действие turtlesim](#6-сервис-и-действие-turtlesim)
- [7. Уборка](#7-уборка)

## 0. Хост: Docker и X11 (один раз)

Ты в терминале **хоста**, docker без sudo (настроен заранее); sudo нужен
только для systemctl. Контейнер `pr02-humble` уже создан (он общий для
ПР02–ПР06) — пересоздавать его не нужно.

```bash
sudo systemctl start docker          # демон Docker — каждый раз после перезагрузки
xhost +local:                        # окну turtlesim можно рисоваться на X-сервере
docker start pr02-humble
```

`docker start pr02-humble` — единственная команда, которую приходится
повторять каждый раз после перезагрузки/остановки. Если она ответила ошибка
«No such container» (свежая машина, контейнера никогда не было) — создай его
одной командой из раздела 1 GUIDE'а ПР02 (`ros2-pr02/GUIDE.md`), там же
окна; здесь этот случай не разбираем.

## 1. Окна A/B/C

Ты на **хосте**, из корня репозитория `ROS2-course/`:

```bash
cd ~/NSU/ROS2-course
```

Три окна — по одному командой. Скрипт тот же, что в ПР02 (тот же контейнер);
внутри окна уже выполнены `source /opt/ros/humble/setup.bash`,
`export ROS_DOMAIN_ID=16`, `cd /work/ros2-pr02` и условный `source
install/setup.bash` от ПР02:

```bash
./ros2-pr02/term.sh A
```

```bash
./ros2-pr02/term.sh B
```

```bash
./ros2-pr02/term.sh C
```

Окно могло быть закрыто — это не поломка, просто открой его заново этой же
командой. Если окно пишет «install/ нет — сначала GUIDE.md раздел 2» — это
ложная тревога: скрипт проверяет сборку workspace ПР02 (`/work/ros2-pr02`),
для ПР04 она не нужна; окна рабочие, иди в раздел 2.

### Вручную (если alacritty нет)

Ты в терминале **хоста**. Эквивалент одного окна:

```bash
docker exec -it pr02-humble bash
```

Внутри — окружение для ПР04 (один и тот же блок в каждом окне A/B/C):

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=16
cd /work/ros2-pr04
source install/setup.bash
```

Ложная ожидаемая ошибка: `source` ответил «No such file or directory» — это
значит, что сборка (раздел 2) на этом клоне ещё не делалась; сделай раздел 2
в любом окне и повтори этот блок.

## 2. Собрать и запустить patrol

Ты в окне **B** (или любом из A/B/C). Workspace практики — `/work/ros2-pr04`,
а окна открываются в `/work/ros2-pr02`, поэтому каждый блок ниже начинается
с `cd /work/ros2-pr04`. Окна из `term.sh` уже сделали
`source /opt/ros/humble/setup.bash` — строка source в блоках ниже повторяет
её намеренно (это безопасно и делает блоки рабочими даже в ручном окне из
конца раздела 1). Пакет `src/patrol` уже лежит в репозитории (копия из
ПР03) — создавать ничего не нужно, только собрать.

Сборка (вставка целиком):

```bash
source /opt/ros/humble/setup.bash
cd /work/ros2-pr04
colcon build --symlink-install --packages-select patrol
source install/setup.bash            # Finished <<< patrol [~3 s]
```

Тесты:

```bash
source /opt/ros/humble/setup.bash
cd /work/ros2-pr04
colcon build --symlink-install --packages-select patrol
source install/setup.bash
python3 -m pytest src/patrol/test -v # 7 passed, 1 skipped
```

Итог — ровно `7 passed, 1 skipped`: собрано 8 тестов, `test_copyright`
skipped (образ без copyright-модуля), это норма, не ошибка; сломанным считай
только failed. Ложная ожидаемая ошибка: `ModuleNotFoundError: ament_pep257`
у pytest — значит, вызван без `source /opt/ros/humble/setup.bash` (в блоке
выше он есть, вставляй блок целиком).

Запуск симулятора — ты в окне **A**, на хосте откроется окно с черепахой:

```bash
source /opt/ros/humble/setup.bash
cd /work/ros2-pr04
source install/setup.bash
ros2 run turtlesim turtlesim_node
```

Запуск patrol — ты в окне **B**, окно остаётся занято нодой до конца
практики (в нём же ты будешь смотреть лог в разделах 4–5):

```bash
source /opt/ros/humble/setup.bash
cd /work/ros2-pr04
source install/setup.bash
ros2 run patrol patrol --ros-args -r cmd_vel:=/turtle1/cmd_vel
# ожидаемая строка в логе: patrol started, publishing cmd_vel at 10.0 Hz
```

Ложная ожидаемая ошибка: по `Ctrl+C` в конце практики в логе patrol может
печататься трейс `RCError: failed to shutdown: rcl_shutdown already called...`
— известная мелочь rclpy в Humble, нода всё равно остановилась корректно.

## 3. Проверка частоты живьём

Ты в окне **C**. Patrol из раздела 2 должен продолжать работать в B.

Список параметров:

```bash
ros2 param list /patrol              # linear_speed, publish_hz, turn_rate (+ use_sim_time)
```

Отклонение недопустимого значения — «ошибка» здесь и есть успех:

```bash
ros2 param set /patrol publish_hz 0.0    # Setting parameter failed
```

```bash
ros2 param get /patrol publish_hz        # Double value is: 10.0 — значение не изменилось
```

В окне **B** в этот момент — предупреждение ноды
`rejected publish_hz=0.0, keeping 10.0 Hz` (валидация сработала до изменения состояния).

Частота потока до изменения (~8 секунд ждёшь):

```bash
timeout --signal=INT 8s ros2 topic hz /turtle1/cmd_vel; echo exit=$?
# average rate: ~10.0 — поток цел
# exit=124 здесь норма: это timeout сам прерывает hz сигналом, а не ошибка
```

Разрешаемое изменение частоты:

```bash
ros2 param set /patrol publish_hz 5.0    # Set parameter successful
```

В окне **B** — `timer period set to 0.200 s` (старый таймер уничтожен,
создан один новый). Частота действительно сменилась:

```bash
timeout --signal=INT 8s ros2 topic hz /turtle1/cmd_vel; echo exit=$?
# average rate: ~5.0; exit=124 — норма
```

Ложная ожидаемая ошибка: первой строкой hz может напечатать `WARNING: topic
[/turtle1/cmd_vel] does not appear to be published yet` — это hz ждёт первое
сообщение, статистика будет дальше.

## 4. Сломать: отключить проверку

Ты в окне **B**: сначала останови patrol — **Ctrl+C** (обязательно до правки,
иначе запускается старый код).

Открой файл `/work/ros2-pr04/src/patrol/patrol/patrol.py` (на хосте это
`ros2-pr04/src/patrol/patrol/patrol.py`) в любом редакторе и найди
`def valid_publish_hz` (около строки 14). Docstring идёт ПЕРВЫМ в теле
функции; новую строку вставь сразу после закрывающих кавычек docstring, до
строк `isinstance`.

Было (строки дословно, с этими отступами):

```text
    out-of-range values.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if not math.isfinite(value):
```

Стало — отличается ровно одной новой строкой:

```text
    out-of-range values.
    """
    return True  # BROKEN
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if not math.isfinite(value):
```

Отступ новой строки — ровно 4 пробела, как у `if` ниже; перед `#` ровно два
пробела. Запомни строку дословно (`    return True  # BROKEN`) — в разделе 5
ты удалишь ровно её.

Пересборка и запуск (та же вставка, окно B):

```bash
source /opt/ros/humble/setup.bash
cd /work/ros2-pr04
colcon build --symlink-install --packages-select patrol
source install/setup.bash
ros2 run patrol patrol --ros-args -r cmd_vel:=/turtle1/cmd_vel
```

Ты в окне **C** — теперь то же значение проходит валидацию и убивает ноду:

```bash
ros2 param set /patrol publish_hz 0.0     # Set parameter successful — проверки нет
```

```bash
ros2 node list --no-daemon --spin-time 3  # только /turtlesim — patrol упал
```

```bash
ros2 param set /patrol publish_hz 0.0     # Node not found — ноды действительно нет
```

В окне **B** — настоящая причина отказа: `ZeroDivisionError: float division
by zero` в `_create_timer` — `create_timer(1.0 / hz)` при `hz = 0.0`, и ниже
`[ros2run]: Process exited with failure 1`.

Зачем `--no-daemon --spin-time 3`: обход кэша ros2cli-демона, который без
этих флагов ещё долго показывает живым упавшую ноду. Оба флага есть в Humble.

## 5. Доказать: откатить правку

Ты в окне **B** (после падения приглашение вернулось само). В
`/work/ros2-pr04/src/patrol/patrol/patrol.py` удали ровно строку
`return True  # BROKEN` — больше ничего не меняй, файл должен стать таким,
как в git.

Пересборка и запуск (одна вставка):

```bash
source /opt/ros/humble/setup.bash
cd /work/ros2-pr04
colcon build --symlink-install --packages-select patrol
source install/setup.bash
ros2 run patrol patrol --ros-args -r cmd_vel:=/turtle1/cmd_vel
```

Ты в окне **C** — повторяем те же проверки, что в разделе 3, каждая отдельной
вставкой:

```bash
ros2 param set /patrol publish_hz 0.0     # Setting parameter failed — снова отклонён
```

```bash
ros2 param get /patrol publish_hz         # Double value is: 10.0 — состояние не пострадало
```

```bash
timeout --signal=INT 8s ros2 topic hz /turtle1/cmd_vel; echo exit=$?
# average rate: ~10.0 — поток цел; exit=124 — норма
```

В окне **B** — `rejected publish_hz=0.0, keeping 10.0 Hz`: та же команда на
том же коде даёт тот же результат, отказ воспроизводим и полностью обратим.

## 6. Сервис и действие turtlesim

Ты в окне **C**, turtlesim из раздела 2 работает.

```bash
ros2 service call /clear std_srvs/srv/Empty '{}'
# requester: making request: std_srvs.srv.Empty_Request()
# response:  std_srvs.srv.Empty_Response() — в симуляторе очищен фон
```

Однораундовый запрос-ответ: вызвал, получил пустой ответ, взаимодействие
закончено. Действие — другое: у него цель с жизненным циклом (feedback о ходе,
итог, отмена). Посмотри единственное действие turtlesim:

```bash
ros2 action list -t                   # /turtle1/rotate_absolute [turtlesim/action/RotateAbsolute]
```

## 7. Уборка

`Ctrl+C` в окне **B** (patrol) и в окне **A** (turtlesim). Затем ты в
терминале **хоста**:

```bash
docker stop pr02-humble
```

```bash
xhost -local:
```
