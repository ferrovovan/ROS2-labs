# ПР04 — параметры patrol: команды, вывод, разбор

ROS 2 Humble, контейнер `osrf/ros:humble-desktop-full`, домен 16, workspace
`ros2-pr04/` (пакет `src/patrol` из ПР03 доработан). Симулятор — launch из ПР02.

## Параметры

`linear_speed=0.5` (0..1 м/с), `turn_rate=0.3` (−1..1 рад/с),
`publish_hz=10.0` (1..30 Гц). Частота проверяется чистой функцией
`valid_publish_hz` (конечное число в диапазоне; NaN/inf/bool/строка — нет) в
`add_on_set_parameters_callback` **до** каких-либо изменений активного
состояния. При допустимом значении прежний таймер `cancel()+destroy()` и
создаётся новый с периодом `1/hz` — двух таймеров не бывает.
`linear_speed`/`turn_rate` читаются в каждом `timer_callback`, их смена сразу
меняет содержимое Twist.

## Тесты (`tests.txt`)

```console
$ python3 -m pytest src/patrol/test -v
7 passed, 1 skipped
```

Случаи чистой функции: допустимые 5.0/1.0/30.0/10; отклоняемые 0.0, −1.0,
NaN, inf, 0.5 (ниже диапазона), 31.0, `True`, `'10'`. Плюс форма команды:
без позы — нули, с позой и параметрами 0.2/−0.5 — соответствующий Twist.

## Стадия «Сломать»: проверка частоты временно отключена

Правка `parameters_callback` (пропуск валидации), затем:

```console
$ ros2 param set /patrol publish_hz 0.0
Set parameter successful
```

Отказ (`broken-run.log`):

```
File ".../patrol.py", line 86, in _create_timer
    self.timer = self.create_timer(1.0 / hz, self.timer_callback)
ZeroDivisionError: float division by zero
[ros2run]: Process exited with failure 1
```

Нода упала целиком; далее (`broken-set.txt`):

```console
$ ros2 param set /patrol publish_hz 0.0
Node not found
$ ros2 node list --no-daemon --spin-time 3
/turtlesim
```

Отказ воспроизводим: то же значение на том же коде даёт то же падение.

## Стадия «Доказать»: проверка возвращена

Тот же тест — ноль отклонён, состояние сохранено (`rejected.txt`):

```console
$ ros2 param set /patrol publish_hz 0.0
Setting parameter failed
$ ros2 param get /patrol publish_hz
Double value is: 10.0
$ ros2 param set /patrol publish_hz -1.0
Setting parameter failed
$ timeout --signal=INT 8s ros2 topic hz /turtle1/cmd_vel
average rate: 10.002      # поток не пострадал
```

В логе ноды: `rejected publish_hz=0.0, keeping 10.0 Hz`.

Допустимое изменение (`hz-5.txt`):

```console
$ ros2 param set /patrol publish_hz 5.0
Set parameter successful
$ timeout --signal=INT 10s ros2 topic hz /turtle1/cmd_vel
average rate: 5.000
```

Лог: `timer period set to 0.200 s`; черепаха продолжает движение (x=6.74).

## Готовые сервис и действие

```console
$ ros2 service call /clear std_srvs/srv/Empty {}
std_srvs.srv.Empty_Response()          # окно очищено
$ ros2 action list -t
/turtle1/rotate_absolute [turtlesim/action/RotateAbsolute]
```

Сервис — однораундовый запрос-ответ: вызвали `/clear`, получили пустой ответ,
на этом взаимодействие закончилось. Действие — цель с жизненным циклом:
в `/turtle1/rotate_absolute` отправляем желаемый угол, получаем поток feedback
о ходе поворота, итоговый результат, и цель можно отменить до завершения.
