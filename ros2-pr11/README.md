# ПР11 · Табличное Q-learning на дискретной полосе

Без ROS: чистый Python 3.10+ (стандартная библиотека), среда из
`.course-kit/v1/rl_intro/` (в git не входит).

- `labs/pr11/train.py` — ε-жадное Q-learning: α=0.20, γ=0.95, 2000 эпизодов
  (seed 0…1999), отдельный `Random(12)` для выбора действий,
  ε=max(0.05, 1−i/1200), при равных Q — первое действие порядка
  `straight,left,right,stop`. Результат — `{"schema_version": 1, "q": …}`
  размером 8×7×4.
- `labs/pr11/tests/test_qlearning.py` — эталонный переход seed=12 и оба числа
  обновления (terminated → 1.20, truncated → 1.96), ε-расписание, порядок при
  равенстве Q.

## Прогон (из `ros2-pr11/`)

```bash
PYTHONPATH=../.course-kit/v1/rl_intro python3 -B -m unittest discover -s labs/pr11/tests -v > evidence/pr11/tests-after.txt 2>&1; echo exit=$?
PYTHONPATH=../.course-kit/v1/rl_intro python3 -B labs/pr11/train.py --output evidence/pr11/q-table.json
python3 -B ../.course-kit/v1/rl_intro/evaluate.py --policy evidence/pr11/q-table.json --output evidence/pr11/evaluation.json
```

Результат зачёта (фиксированные 10 EVAL_SEEDS, в обучении не участвовали):
**Q-политика 10/10 финишей** против 6/10 у «прямо», return 15.18 ± 0.29
против 7.04 ± 9.16; разбор пары трасс и предел применимости —
[evidence/pr11/interpretation.md](evidence/pr11/interpretation.md).

Терминальные состояния (remaining=0, |offset|>3) вне таблицы — бутстрап
считается только при `terminated=False`.
