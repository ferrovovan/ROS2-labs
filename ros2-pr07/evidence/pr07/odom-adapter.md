# Одометрия: нормализация frames и владелец tf (ПР07)

## Исходные и нормализованные frames

| | Исходное (`/vehicle/odom_gz`, из SDF/bridge) | Нормализованное (`/vehicle/odom`) |
| --- | --- | --- |
| `header.frame_id` | `course_ackermann/odom` | `odom` |
| `child_frame_id` | `course_ackermann/base_link` | `base_link` |

Зафиксировано живым прогоном: `ros2 topic echo /vehicle/odom_gz --once --field header`
→ `frame_id: course_ackermann/odom` (child — `course_ackermann/base_link`, см.
`ign topic -e -t /model/course_ackermann/odometry` в `drive-path.txt`).

Единственный адаптер `course_simulation/odom_adapter.py`:

- снимает **ровно** префикс `course_ackermann/` (строгое сравнение с
  `course_ackermann/odom` / `course_ackermann/base_link`);
- отклоняет сообщения с другим префиксом или нечисловыми значениями
  (`normalize_odometry` возвращает None; в логи — счётчик отклонений);
- сохраняет `stamp`, `pose`, `twist` и обе `covariance` без изменений;
- в launch bridge объявлен на `/vehicle/odom_gz` — нормализация выполняется
  **ровно один раз**, до записи.

## Владельцы tf

| Ребро | Тип | Владелец |
| --- | --- | --- |
| `odom → base_link` | dynamic (`/tf`) | `odom_adapter` — единственный издатель |
| `base_link → camera_link / lidar_link / imu_link`, колёса | fixed (`/tf_static`) | `robot_state_publisher` (ПР06) |

`ros2 topic info -v /tf_static`: Publisher count: 1 (RSP), RELIABLE +
TRANSIENT_LOCAL — recorder, запущенный позже, получает fixed-преобразования.

Проверка живым прогоном (`drive-path.txt`): `ros2 run tf2_ros tf2_echo odom
base_link --ros-args -p use_sim_time:=true` → `Translation: [3.354, 1.449,
0.000]` — то же положение, что в `/vehicle/odom` (3.09, 1.17 на момент чуть
раньше; машина продолжает двигаться).

## Тест сохранения метки времени

`test/test_adapters.py` (15 passed):

- `test_normalize_frames_and_preserve_stamp_pose_twist_cov` —
  `out.header.stamp == src.header.stamp` (sec=7, nanosec=123456789 сохраняется),
  равны pose, twist и обе covariance;
- `test_tf_carries_same_stamp` — tf `odom→base_link` публикуется с той же
  меткой, что и Odometry-сообщение;
- `test_foreign_prefix_rejected`, `test_nonfinite_pose_rejected` — чужой
  префикс и NaN отклоняются.
