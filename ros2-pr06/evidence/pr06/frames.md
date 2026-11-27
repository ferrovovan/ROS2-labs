# ПР06 — дерево кадров и владельцы публикаций

Модель `course_ackermann` (`src/course_description/urdf/vehicle.urdf.xacro`),
размеры из course kit SDF. Единицы СИ, оси по REP-103: x — вперёд, y — влево,
z — вверх. Дерево подтверждено `view_frames` (evidence/pr06/frames.pdf).

## Связи (родитель → потомок)

| Связь (joint) | Тип | Родитель | Потомок | Ожидаемое преобразование (xyz) | Владелец публикации |
| --- | --- | --- | --- | --- | --- |
| chassis (root) | — | — | `base_link` | корень дерева | — |
| camera_joint | fixed | base_link | camera_link | (0.28, 0.00, 0.38), rpy 0 | robot_state_publisher, `/tf_static` |
| lidar_joint | fixed | base_link | lidar_link | (0.28, 0.00, 0.38), rpy 0 | robot_state_publisher, `/tf_static` |
| imu_joint | fixed | base_link | imu_link | (0.28, 0.00, 0.38), rpy 0 | robot_state_publisher, `/tf_static` |
| front_left_steering_joint | revolute z | base_link | front_left_knuckle | (0.40, 0.31, 0) | robot_state_publisher, `/tf` (нужен joint_states) |
| front_right_steering_joint | revolute z | base_link | front_right_knuckle | (0.40, −0.31, 0) | robot_state_publisher, `/tf` |
| front_left_wheel_joint | continuous | front_left_knuckle | front_left_wheel | (0, 0, 0), ось 0 1 0 | robot_state_publisher, `/tf` |
| front_right_wheel_joint | continuous | front_right_knuckle | front_right_wheel | (0, 0, 0), ось 0 1 0 | robot_state_publisher, `/tf` |
| rear_left_wheel_joint | continuous | base_link | rear_left_wheel | (−0.40, 0.31, 0), ось 0 1 0 | robot_state_publisher, `/tf` |
| rear_right_wheel_joint | continuous | base_link | rear_right_wheel | (−0.40, −0.31, 0), ось 0 1 0 | robot_state_publisher, `/tf` |

Владелец публикации — ровно один на каждое преобразование:
`robot_state_publisher` по `robot_description` + `joint_states`. Других издателей
`/tf_static` нет (`topic info /tf_static --verbose`: Publisher count: 1). Перед
каждым повторным запуском прежний launch останавливается: два издателя
`/tf_static` дали бы случайный ответ.

Колёса и рулевые кулаки — подвижные связи: в дереве tf они появляются только
при публикациях `joint_states`, поэтому `view_frames` при неподвижной модели
показывает три фиксированных звена сенсоров. Для зачёта это не требуется.

## Проверка

- `check_urdf` — дерево связно и ациклично (`model-check.txt`).
- `ros2 run tf2_ros tf2_echo base_link lidar_link` → Translation (0.280, 0.000,
  0.380) — ровно ожидаемое значение (`tf2-echo-fixed.txt`).
- `view_frames` — то же дерево (`frames.pdf`): root `base_link`, фиксированные
  дети camera/lidar/imu.
- RViz с Fixed Frame=base_link отображает RobotModel и TF (`rviz.log`);
  `map`/`odom` не публикуются — ошибки такого Fixed Frame ожидаемы и не
  относятся к URDF.
- QoS: `/tf_static` = RELIABLE + TRANSIENT_LOCAL, `/tf` = RELIABLE + VOLATILE
  (`tf-qos.txt`).
- pytest структуры (`tests.txt`, 5 passed): связность/ацикличность, ожидаемые
  родители сенсоров, offset лидара, СИ-размеры, физичность тензоров инерции.

## Дефект и исправление

В дефектной итерации `lidar_joint` получил родителя `camera_link` с прежним
offset (0.28, 0, 0.38). Структурно дерево осталось валидным — `check_urdf` его
принял, — но `tf2_echo base_link lidar_link` показал (0.560, 0.000, 0.760)
(сумма двух одинаковых offset), а тест ожидаемого родителя
`test_sensor_parents_and_fixed_type` упал (`test-broken.txt`,
`tf2-echo-broken.txt`). После возврата `parent=base_link` тот же тест зелёный,
`tf2_echo` снова даёт (0.280, 0.000, 0.380) (`test-fixed.txt`,
`tf2-echo-fixed.txt`).

Вывод: структурная корректность (`check_urdf`) не доказывает геометрию —
проверяются и ожидаемый родитель каждого сенсора, и конкретное преобразование.
