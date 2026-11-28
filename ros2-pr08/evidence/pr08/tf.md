# ПР08: дерево tf2 и метрики локализации

## Кто кому какой кадр (контракт ПР08)

```
map ──(AMCL, единственный владелец)── odom ──(odom_adapter из записи ПР07)── base_link
                                                                 └─(robot_state_publisher, /tf_static)─ lidar_link / imu_link / camera_link
```

- `odom→base_link` и статика `base_link→lidar_link` приходят из записи
  `fixtures/pr08-run3` (`/tf`, `/tf_static`); при replay второго владельца тех
  же связей запускать нельзя.
- `map→odom` публикует только AMCL (`tf_broadcast: true`).

## Измерение

`measure_localization.py` синхронизирован с симуляционным временем (`/clock`
от `ros2 bag play`): `t0` — первые часы; warmup 10 с, окно 20 с, 10 запросов
`map→odom` в симуляционную секунду = 200 запросов; из них считывается ровно
один `lookup_transform` на каждое сообщение `/clock` (целочисленное расписание
`s + k*0.1`, без дрейфа). Параллельно копятся `/amcl_pose` со штампом в окне;
медиана — по `cov[0]+cov[7]`.

## Результат исправленного прогона (evidence/pr08/measure_result.json)

| Метрика | Порог | Получено |
|---|---|---|
| tf_availability (map→odom) | ≥ 0.95 | **1.0** (200/200) |
| amcl_pose samples в окне | ≥ 10 | **49** |
| медиана cov[0]+cov[7], м² | ≤ 0.25 | **0.0517** |
| длительность записи | ≥ 30 с | **41.9 с** |

Проверка отчёта: `python3 ../.course-kit/v1/tools/validate_localization.py
evidence/pr08/localization.json --schema ... --map-yaml ... --map-pgm ...`
→ `evidence/pr08/schema-check.txt` («схема, метрики и SHA-256 карты корректны»).

## Найденные при отладке грабли (важно для повтора)

1. AMCL Humble берёт одометрию из tf2, но подписан на относительный `odom`
   (в графе — `/odom`), которого в записи нет. Без remap `odom→/vehicle/odom`
   фильтр ни разу не обновляется: публикуется только начальная поза
   (`/amcl_pose` = 1 шт., `tf map→odom` при этом есть — ложно-зелёная доступность!).
   Лечится в launch (профиль amcl.yaml обязателен и не правится):
   `remappings=[('odom','/vehicle/odom')]` + `{'odom_topic': '/vehicle/odom'}`.
2. Профильный `transform_tolerance: 0.2` с MessageFilter AMCL молча съедает
   все сканы при RTF≈0.5 (replay медленнее реального времени) — фильтр не
   обновляется. В launch переопределён на 2.0.
3. Стоячая запись убивает метрики: при `odom x≡0` частицы не перевзвешиваются,
   `/amcl_pose` не приходит ни одного. Первая запись (pr08-run2) оказалась
   стоячей (мир стартовал дважды/одометрия не текла) — переписана (pr08-run3)
   с гейтами: живой разгон ≥7 м до остановки bag + пост-валидация читалкой
   (`x в окне 10–30 с растёт ≥2 м`, длительность ≥32 с).

Дефектная стадия (`base_frame_id: chassis`) — в `defect-broken.txt` /
`defect-symptom.txt`.
