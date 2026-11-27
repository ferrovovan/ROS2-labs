# ПР02 — топики и типы (ROS 2 Humble)

## Основные топики опыта

| Топик | Тип | Назначение |
| --- | --- | --- |
| `/turtle1/cmd_vel` | `geometry_msgs/msg/Twist` | команда движения: turtlesim подписан на него |
| `/turtle1/pose` | `turtlesim/msg/Pose` | текущее положение/скорость черепахи (`ros2 topic type` подтверждает) |

Имя типа позы зависит от дистрибутива: Jazzy — `turtlesim/msg/Pose`,
Lyrical — `turtlesim_msgs/msg/Pose`. У нас Humble, вывод команды —
`turtlesim/msg/Pose`.

В ошибочном опыте использован тот же тип на топике `/cmd_vel` (без
префикса `/turtle1`) — тип совпадает, подписчика нет.

## Поля `geometry_msgs/msg/Twist`

```
Vector3  linear     # линейная скорость, м/с
    float64 x       # вперёд/назад по оси x — в turtlesim: поступательная скорость черепахи
    float64 y       # не используется turtlesim (2D)
    float64 z       # не используется turtlesim
Vector3  angular    # угловая скорость, рад/с
    float64 x       # не используется turtlesim
    float64 y       # не используется turtlesim
    float64 z       # вокруг оси z — в turtlesim: поворот (z>0 — против часовой)
```

В опыте публиковался `{linear: {x: 1.0}, angular: {z: 0.5}}` — движение
вперёд с одновременным поворотом; это видно по росту x, y и theta в
`pose-after-once.txt`.

## Поля `turtlesim/msg/Pose`

| Поле | Смысл |
| --- | --- |
| `x`, `y` | координаты черепахи в окне (0..11) |
| `theta` | ориентация, рад |
| `linear_velocity` | текущая линейная скорость |
| `angular_velocity` | текущая угловая скорость |
