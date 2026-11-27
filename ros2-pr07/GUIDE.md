# GUIDE ПР07 — команды для терминала

Headless-симуляция Gazebo (mcity-minimal + course_ackermann), мост ros_gz,
адаптеры Ackermann→Gazebo и нормализация одометрии. Терминал **A** — launch
симуляции (не закрывать до конца работы), **B** — проверки, **C** — запись
bag. Всё внутри контейнера `pr07-humble` (образ `osrf/ros:humble-desktop-full`
+ `ros-humble-ros-gz`, `ros-humble-ackermann-msgs`, `ros-humble-rosbag2-storage-mcap`).

Workspace — `ros2-pr07/`, пакеты `src/course_simulation` и
`src/course_description` (из ПР06). Курс-кит: `.course-kit/v1` (`v1-w07`).
Среда курса по lock — Ubuntu 26.04/Lyrical/Jetty; здесь сознательная связка
Humble/Fortress (тот же курс, контейнеры ПР01–ПР06), версии зафиксированы в
evidence.

## 0. Хост (один раз)

```bash
sudo systemctl start docker
docker start pr07-humble
```

## 1. В каждом терминале: окружение

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=14
export GZ_PARTITION=pr07   # изоляция gz-транспорта Gazebo от других лаб/сессий
unset DISPLAY          # headless: OGRE2/EGL surfaceless, X-сервер не нужен
```

## 2. Собрать и проверить входы (офлайн, без нод)

```bash
cd /work/ros2-pr07
colcon build --symlink-install --packages-up-to course_simulation
source install/setup.bash
python3 -m pytest src/course_simulation/test -q    # 15 passed
export GZ_SIM_RESOURCE_PATH="$PWD/src/course_simulation/models${GZ_SIM_RESOURCE_PATH:+:$GZ_SIM_RESOURCE_PATH}"
ign sdf -k src/course_simulation/models/course_ackermann/model.sdf   # Valid.
```

`ign sdf -k` мира с `model://` проверяется только живым запуском (resolver URI
вне runtime не работает) — шаг 3 это и делает.

## 3. Headless-запуск симуляции (A)

Один launch поднимает: сервер Gazebo, robot_state_publisher, ОДИН bridge и оба
адаптера; живёт до Ctrl+C. Внутри launch путь к моделям добавляется в env сам.

```bash
cd /work/ros2-pr07
source install/setup.bash
ros2 launch course_simulation simulation.launch.py \
  world:=$PWD/src/course_simulation/worlds/mcity-minimal.sdf \
  bridge_config:=$PWD/src/course_simulation/config/bridge.yaml \
  headless:=true
```

Ожидать: `[gz_server-1] ... Laser scans ... advertised on [/vehicle/scan]`,
`[odom_adapter-5] /vehicle/odom_gz [course_ackermann/odom->...] -> /vehicle/odom`.

## 4. Живые проверки (B)

```bash
cd /work/ros2-pr07
source install/setup.bash
timeout 10 ros2 node list
#   /ackermann_gz_adapter /odom_adapter /robot_state_publisher /ros_gz_bridge
#   (сразу после старта может быть пусто — discovery, повтори)
timeout 8 ros2 topic echo /clock --once          # sim-время растёт
timeout 8 ros2 topic hz /vehicle/scan            # Ctrl+C для остановки
```

## 5. Полный путь команды (B)

```bash
ros2 run course_simulation drive_source --speed 0.6 --steering 0.2 &
sleep 4
timeout 5 ros2 topic echo /vehicle/gz_cmd_vel --once     # linear.x=0.6, angular.z≈0.152
timeout 5 ign topic -e -t /model/course_ackermann/cmd_vel -n 1   # те же числа в Gazebo
timeout 8 ros2 topic echo /vehicle/odom --once           # x растёт
timeout 8 ros2 run tf2_ros tf2_echo odom base_link --ros-args -p use_sim_time:=true
```

Завершить нулевой командой:

```bash
ros2 run course_simulation drive_source --speed 0 --steering 0 --once
```

## 6. Частоты, QoS, время симуляции (B)

```bash
timeout 12 ros2 topic hz --window 20 /vehicle/scan      # Ctrl+C (или timeout)
timeout 6 ros2 topic info -v /vehicle/imu                # Publisher count: 1, BEST_EFFORT
timeout 6 ros2 topic info -v /tf_static                  # 1 издатель, RELIABLE + TRANSIENT_LOCAL
```

Заявленные частоты SDF (камера 20, лидар 5, IMU 100, odom 50 Гц) на реальном
наблюдателе ниже примерно во столько раз, каков RTF (~0.5–0.7 при софт-рендере
EGL/swrast без GPU) — update_rate считается по sim-времени.

## 7. Сломать: опечатка в gz-топике IMU (A — остановить, B — диагностика)

В A `Ctrl+C`. Перезапустить launch с дефектной копией (в
`config/bridge-broken.yaml` набрано `/vehilce/imu`):

```bash
ros2 launch course_simulation simulation.launch.py \
  world:=$PWD/src/course_simulation/worlds/mcity-minimal.sdf \
  bridge_config:=$PWD/src/course_simulation/config/bridge-broken.yaml \
  headless:=true &
source install/setup.bash
timeout 8 ros2 topic info -v /vehicle/imu      # Publisher count: 1 — мост выглядит живым!
timeout 5 ros2 topic echo /vehicle/imu --once; echo exit=$?   # exit=124 — данных нет
timeout 6 ign topic -i -t /vehicle/imu          # а в Gazebo-топик данные ИДУТ
timeout 6 ign topic -l | grep vehicle/imu
grep -n vehilce src/course_simulation/config/bridge-broken.yaml
```

Вывод: `topic info` сам по себе не доказывает прохождение — bridge остаётся
ROS-издателем пустого топика.

## 8. Доказать: вернуться на исправленный YAML, без второго моста (A)

Остановить (`Ctrl+C` в A; если закрывался только B — `pkill -INT -f launch`
в A не нужен, launch был в фоне B). Запустить шаг 3 с `bridge.yaml` и:

```bash
timeout 8 ros2 topic echo /vehicle/imu --once; echo exit=$?   # exit=0, данные есть
timeout 6 ros2 topic info -v /vehicle/imu | grep -m1 Publisher # Publisher count: 1 (тот же мост)
```

## 9. Запись ≥30 с sim-времени (C) — вход ПР08

Каталог записи не должен существовать. При RTF<1 real-секунд нужно больше:
150 real ≈ 45 sim.

```bash
cd /work/ros2-pr07
source install/setup.bash
timeout --preserve-status --signal=INT --kill-after=5s 150s \
  ros2 bag record --storage mcap --use-sim-time -o fixtures/pr07-sensors \
  /vehicle/camera/image_raw /vehicle/scan /vehicle/imu /vehicle/odom \
  /tf /tf_static /clock
ros2 bag info fixtures/pr07-sensors | tee evidence/pr07/bag-info.txt
```

Duration ≥ 30 с (по `/clock`), ненулевые счётчики всех семи топиков.

## 10. Тесты и autocheck

```bash
cd /work/ros2-pr07
python3 -m pytest src/course_simulation/test -q      # 15 passed
python3 -m pytest src/course_description/test -q     # 5 passed
python3 ../.course-kit/v1/tools/check_practice.py PR07 --submission .
#   ожидание: «на доработку — отсутствует …/report.json» — так у всех ПР02–ПР07,
#   report.json по решению студента не заводится; required_paths манифеста при этом полны
```

## 11. Уборка

`Ctrl+C` в A; на хосте `docker stop pr07-humble`.
