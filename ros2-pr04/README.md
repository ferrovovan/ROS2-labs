# ПР04. Параметры ноды patrol с валидацией и пересозданием таймера

Workspace — `ros2-pr04/` (копия пакета `patrol` из ПР03 с параметрами),
контейнер `pr02-humble`, домен 12. Команды повторения — [GUIDE.md](GUIDE.md).
Прогнано заново 20.11.2026: полный цикл зелёный.

## Что сделано

Параметры `linear_speed` (0..1), `turn_rate` (−1..1), `publish_hz` (1..30).

- `parameters_callback` через `add_on_set_parameters_callback`: чистая функция
  `valid_publish_hz` проверяет вход **до** изменения состояния (отбраивает
  bool, NaN, inf, 0, отрицательные, вне диапазона, нечисловые типы);
- при успехе старый таймер `cancel()+destroy()`, создаётся новый с периодом
  `1/hz` — двух активных таймеров никогда нет;
- `python3 -m pytest src/patrol/test` — 7 passed: 5.0/1.0/30.0 ок; 0, −1, NaN,
  inf, вне диапазона, bool, строка — отклоняются.

## Стадии

- **Сломать** (валидация временно отключена): `ros2 param set /patrol
  publish_hz 0.0` → «Set parameter successful», но нода падает с
  `ZeroDivisionError` в `create_timer(1.0/0)`; `/patrol` исчезает из
  `ros2 node list`.
- **Доказать** (проверка возвращена, пересборка): тот же set → «Setting
  parameter failed»; `ros2 param get /patrol publish_hz` → 10.0 (прежнее);
  поток `cmd_vel` цел (10.0 Гц); валидный set 5.0 → hz = 5.000.

Дополнительно отработаны сервисы и действия turtlesim:
`ros2 service call /clear std_srvs/srv/Empty '{}'` (запрос/ответ) и
`ros2 action list -t` → `/turtle1/rotate_absolute`.

## Вывод

Валидация параметра времени — часть контракта ноды: проверять до изменения
состояния, иначе «успешный» set калечит ноду (а падение отклонённого ранее
значения показано на стадии «сломать»).

## Evidence

`evidence/pr04/` — `parameters.md`, `tests.txt`, broken-logs, `rejected.txt`,
`hz-5.txt`, `clear-service.txt`.
