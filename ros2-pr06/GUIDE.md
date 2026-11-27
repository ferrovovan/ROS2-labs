# GUIDE ПР06 — команды для терминала

Параметризованный URDF/Xacro, robot_state_publisher, дерево tf2, QoS
`/tf_static`. Терминал **A** — rsp.launch, **B** — проверки. Всё внутри
контейнера `pr02-humble`. Размеры из course kit SDF: база 1.05×0.52×0.22
при z=0.12, колёсная база 0.8, r=0.12, сенсоры (0.28, 0, 0.38); REP-103, СИ.

## 0. Хост (один раз)

```bash
sudo systemctl start docker
docker start pr02-humble
```

## 1. В каждом терминале: окружение

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=13
```

## 2. Собрать и проверить модель (офлайн, без нод)

```bash
cd /work/ros2-pr06
colcon build --symlink-install --packages-select course_description
source install/setup.bash
xacro src/course_description/urdf/vehicle.urdf.xacro > /tmp/vehicle.urdf
check_urdf /tmp/vehicle.urdf          # root base_link, children: camera/knuckles/wheels/imu/lidar
python3 -m pytest src/course_description/test -v    # 5 passed
```

## 3. Запустить robot_state_publisher (A)

Убедиться, что прежний rsp не жив (два издателя /tf_static ломают наблюдения):

```bash
ros2 launch course_description rsp.launch.py
```

## 4. Проверить дерево tf2 (B)

```bash
ros2 node list                                  # /robot_state_publisher
timeout 5s ros2 run tf2_ros tf2_echo base_link lidar_link
#   - Translation: [0.280, 0.000, 0.380]
timeout 20s ros2 run tf2_tools view_frames -o frames   # frames.pdf + frames.gv в текущем каталоге
# без -o файлы выйдут с меткой времени: frames_2026-11-27_16.18.41.pdf и т.п.
```

RViz (окно на хосте, опционально): Fixed Frame = `base_link`, плагин
RobotModel (topic `/robot_description`, Durability **Transient Local**) + TF.

## 5. QoS /tf_static (B) — профиль задавать флагами явно

```bash
ros2 topic info /tf_static --verbose
#   Publisher count: 1; Reliability: RELIABLE; Durability: TRANSIENT_LOCAL
timeout 4s ros2 topic echo /tf_static --once \
  --qos-durability transient_local --qos-reliability reliable; echo exit=$?   # 0
timeout 4s ros2 topic echo /tf_static --once \
  --qos-durability volatile --qos-reliability reliable; echo exit=$?          # 124
```

## 6. Сломать: lidar под camera_link

A: `Ctrl+C`. В `src/course_description/urdf/vehicle.urdf.xacro` в макросе
`sensor_link` сделать `params="name size parent:=base_link"`, в его fixed joint
`<parent link="${parent}"/>`, и вызвать
`<xacro:sensor_link name="lidar_link" size="0.08" parent="camera_link"/>`.
Затем:

```bash
xacro src/course_description/urdf/vehicle.urdf.xacro | check_urdf /dev/stdin
#   дерево ПРИНЯТО: lidar_link — child у camera_link
python3 -m pytest src/course_description/test -q   # test_sensor_parents_and_fixed_type FAILED
ros2 launch course_description rsp.launch.py &     # (в другом окне или с &)
ros2 topic echo /tf_static --once --qos-durability transient_local --qos-reliability reliable >/dev/null
ros2 run tf2_ros tf2_echo base_link lidar_link
#   Translation: [0.560, 0.000, 0.760] — сумма двух offset
```

## 7. Доказать: вернуть parent=base_link

Остановить launch (`Ctrl+C`), откатить xacro и сделать **чистую** пересборку
пакета (symlink-установка не обновляет удалённые/переименованные data_files):

```bash
rm -rf build/course_description install/course_description
colcon build --symlink-install --packages-select course_description
python3 -m pytest src/course_description/test -q    # 5 passed
ros2 launch course_description rsp.launch.py        # A
ros2 run tf2_ros tf2_echo base_link lidar_link      # снова [0.280, 0.000, 0.380]
```

## 8. Уборка

`Ctrl+C` в A; на хосте `docker stop pr02-humble`.
